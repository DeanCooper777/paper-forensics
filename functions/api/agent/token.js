import { sealSession, unsealSession } from "../../_lib/session.js";

// POST /api/agent/token — mints a 24-hour sealed token so the user's AI agent
// can open Pull Requests and queue items on philmade/paper-forensics AS the signed-in user.
export async function onRequestPost({ request, env }) {
  const session = await unsealSession(request.headers.get("cookie") || "", env.SESSION_SECRET);
  if (!session || !session.token || !session.login) {
    return Response.json({ error: "Sign in with GitHub first." }, { status: 401 });
  }

  const expiresAt = Date.now() + 24 * 60 * 60 * 1000;
  const sealed = await sealSession(
    {
      kind: "agent_token",
      login: session.login,
      name: session.name || session.login,
      token: session.token,
      exp: expiresAt,
    },
    env.SESSION_SECRET
  );

  return Response.json({
    ok: true,
    login: session.login,
    agent_token: `cs_tok_${sealed}`,
    expires_at: new Date(expiresAt).toISOString(),
  });
}
