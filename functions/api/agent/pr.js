import { unsealSession } from "../../_lib/session.js";

const UPSTREAM_OWNER = "philmade";
const UPSTREAM_REPO = "paper-forensics";
const UPSTREAM = `${UPSTREAM_OWNER}/${UPSTREAM_REPO}`;

const INTENT_RE = /\b(?:fraud|fraudulent|deliberately\s+fabricated|intentionally\s+faked|scientific\s+misconduct)\b/i;
const VALID_OUTCOMES = new Set(["flawed", "unsupported", "cannot-certify", "overstated", "inconclusive", "sound"]);

async function gh(path, token, opts = {}) {
  const resp = await fetch(`https://api.github.com${path}`, {
    method: opts.method || "GET",
    headers: {
      Authorization: `Bearer ${token}`,
      "User-Agent": "case.science",
      Accept: "application/vnd.github+json",
      "Content-Type": "application/json",
    },
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const text = await resp.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { message: text };
  }
  return { ok: resp.ok, status: resp.status, data };
}

function toBase64Utf8(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin);
}

async function resolveAgentAuth(request, env) {
  const auth = request.headers.get("authorization") || "";
  const m = auth.match(/^Bearer\s+cs_tok_(.+)$/i);
  if (m) {
    const payload = await unsealSession(`cs_gh_session=${m[1]}`, env.SESSION_SECRET);
    if (payload && payload.kind === "agent_token" && payload.exp > Date.now() && payload.token) {
      return payload;
    }
    return null;
  }
  return unsealSession(request.headers.get("cookie") || "", env.SESSION_SECRET);
}

function preflightValidate(auditObj) {
  const errors = [];
  for (const req of ["schema_version", "target", "title", "summary", "outcome", "flags", "method"]) {
    if (auditObj[req] === undefined || auditObj[req] === null) errors.push(`Missing required field: ${req}`);
  }
  if (auditObj.outcome && !VALID_OUTCOMES.has(String(auditObj.outcome))) {
    errors.push(`Invalid outcome '${auditObj.outcome}'. Must be one of: ${[...VALID_OUTCOMES].join(", ")}`);
  }
  if (Array.isArray(auditObj.flags)) {
    for (const fl of auditObj.flags) {
      if (INTENT_RE.test(String(fl?.claim || ""))) {
        errors.push(`Zero-intent violation in flag claim: "${fl.claim}"`);
      }
    }
  }
  return errors;
}

// GET /api/agent/pr — self-documenting contract for cold-start agents.
export async function onRequestGet() {
  return Response.json({
    endpoint: "POST https://case.science/api/agent/pr",
    auth: "Authorization: Bearer cs_tok_... (human signs in at https://case.science -> Take part -> Coding agent -> Copy prompt)",
    supports: ["Create new audit PR", "Update existing audit PR (automatically resolves existing file sha)"],
    payload: {
      slug: "PMC1234567 (letters, digits, '.', '_', '-' only — e.g. PMC..., NCT..., NATURE-...)",
      pr_title: "Optional PR title",
      closes_issue: "Optional queue issue number (integer)",
      audit_json: {
        schema_version: "1.0",
        target: "DOI, PMCID, or NCT ID",
        title: "Paper or trial title",
        summary: "Plain-English factual summary",
        outcome: "flawed | unsupported | cannot-certify | overstated | inconclusive | sound",
        flags: [],
        method: [{ name: "Deterministic check", detail: "..." }],
      },
      recipes: { "reconcile.py": "assert 1 + 1 == 2\n" },
    },
    docs: "https://case.science/agents.md",
  });
}

// POST /api/agent/pr — creates or updates audits/<slug>/audit.json + recipes/*.py and opens a PR AS the user.
export async function onRequestPost({ request, env }) {
  const user = await resolveAgentAuth(request, env);
  if (!user || !user.token || !user.login) {
    return Response.json(
      {
        error: "Invalid or expired agent token.",
        how_to_get_token: "Have your human sign in at https://case.science -> Take part -> Coding agent -> Copy prompt.",
      },
      { status: 401 }
    );
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return Response.json({ error: "Invalid JSON body." }, { status: 400 });
  }

  const rawSlug = String(body.slug || "").trim();
  if (!/^[a-zA-Z0-9][a-zA-Z0-9._-]{1,80}$/.test(rawSlug)) {
    return Response.json(
      { error: "Invalid slug. Use an identifier like 'PMC1234567' or 'NCT00811798' (no slashes or spaces)." },
      { status: 400 }
    );
  }
  const slug = rawSlug;
  const auditObj = body.audit_json;
  const recipes = body.recipes && typeof body.recipes === "object" ? body.recipes : {};
  if (!auditObj || typeof auditObj !== "object") {
    return Response.json({ error: "Required field: audit_json (object)." }, { status: 400 });
  }

  const preflightErrors = preflightValidate(auditObj);
  if (preflightErrors.length) {
    return Response.json({ error: "Preflight validation failed.", details: preflightErrors }, { status: 422 });
  }

  const token = user.token;
  const login = user.login;

  // 1. Ensure fork exists and is synced with upstream main (if not owner)
  let targetOwner = UPSTREAM_OWNER;
  if (login.toLowerCase() !== UPSTREAM_OWNER.toLowerCase()) {
    targetOwner = login;
    const forkCheck = await gh(`/repos/${login}/${UPSTREAM_REPO}`, token);
    if (!forkCheck.ok) {
      const forkCreate = await gh(`/repos/${UPSTREAM}/forks`, token, { method: "POST", body: {} });
      if (!forkCreate.ok) {
        return Response.json({ error: "Could not fork repository under your account.", detail: forkCreate.data }, { status: 502 });
      }
      await new Promise((r) => setTimeout(r, 2500));
    } else {
      // Sync existing fork with upstream main so baseSha exists on the fork
      await gh(`/repos/${login}/${UPSTREAM_REPO}/merge-upstream`, token, {
        method: "POST",
        body: { branch: "main" },
      });
    }
  }

  // 2. Read main SHA from targetOwner (guaranteed to exist on targetOwner)
  const targetRef = await gh(`/repos/${targetOwner}/${UPSTREAM_REPO}/git/ref/heads/main`, token);
  if (!targetRef.ok) {
    return Response.json({ error: "Could not read main branch ref.", detail: targetRef.data }, { status: 502 });
  }
  const baseSha = targetRef.data.object.sha;

  // 3. Create branch audit/<slug>-<ts>
  const branch = `audit/${slug}-${Date.now().toString(36).slice(-4)}`;
  const refRes = await gh(`/repos/${targetOwner}/${UPSTREAM_REPO}/git/refs`, token, {
    method: "POST",
    body: { ref: `refs/heads/${branch}`, sha: baseSha },
  });
  if (!refRes.ok) {
    return Response.json({ error: "Could not create branch.", detail: refRes.data }, { status: 502 });
  }

  // Helper to upsert a file (fetches existing sha if updating an existing audit/recipe!)
  async function upsertFile(repoPath, contentStr, message) {
    const existing = await gh(`/repos/${targetOwner}/${UPSTREAM_REPO}/contents/${repoPath}?ref=${encodeURIComponent(branch)}`, token);
    const putBody = { message, content: toBase64Utf8(contentStr), branch };
    if (existing.ok && existing.data?.sha) putBody.sha = existing.data.sha;
    return gh(`/repos/${targetOwner}/${UPSTREAM_REPO}/contents/${repoPath}`, token, {
      method: "PUT",
      body: putBody,
    });
  }

  // 4. Commit audits/<slug>/audit.json
  const putAudit = await upsertFile(
    `audits/${slug}/audit.json`,
    JSON.stringify(auditObj, null, 2) + "\n",
    `audit(${slug}): add or update verified audit via case.science`
  );
  if (!putAudit.ok) {
    return Response.json({ error: "Could not commit audit.json.", detail: putAudit.data }, { status: 502 });
  }

  // 5. Commit recipes/*.py
  for (const [fname, code] of Object.entries(recipes)) {
    const safeName = String(fname).replace(/[^a-zA-Z0-9._-]/g, "");
    if (!safeName.endsWith(".py")) continue;
    const putRec = await upsertFile(
      `audits/${slug}/recipes/${safeName}`,
      String(code),
      `audit(${slug}): add or update recipe ${safeName}`
    );
    if (!putRec.ok) {
      return Response.json({ error: `Could not commit recipe ${safeName}.`, detail: putRec.data }, { status: 502 });
    }
  }

  // 6. Open Pull Request on philmade/paper-forensics AS @login
  const prTitle = String(body.pr_title || `Audit ${slug}: ${auditObj.title || slug}`).slice(0, 140);
  const prLines = [
    `Submitted via **case.science** as **@${login}**.`,
    "",
    `- **Target:** \`${auditObj.target || slug}\``,
    `- **Outcome:** \`${auditObj.outcome || "inconclusive"}\``,
    `- **Summary:** ${auditObj.summary || ""}`,
  ];
  if (body.closes_issue && Number.isInteger(Number(body.closes_issue))) {
    prLines.push("", `Closes #${Number(body.closes_issue)}`);
  }

  const headRef = targetOwner === UPSTREAM_OWNER ? branch : `${targetOwner}:${branch}`;
  const prRes = await gh(`/repos/${UPSTREAM}/pulls`, token, {
    method: "POST",
    body: { title: prTitle, head: headRef, base: "main", body: prLines.join("\n") },
  });
  if (!prRes.ok) {
    return Response.json({ error: "Could not open Pull Request.", detail: prRes.data }, { status: 502 });
  }

  return Response.json({
    ok: true,
    author: login,
    pr_number: prRes.data.number,
    pr_url: prRes.data.html_url,
    branch,
  });
}
