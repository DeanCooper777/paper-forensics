import { sealSession, sessionCookieHeader } from "../../_lib/session.js";

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url);
  const code = url.searchParams.get("code");
  const state = url.searchParams.get("state");
  const cookieHeader = request.headers.get("cookie") || "";
  const stateMatch = cookieHeader.match(/(?:^|;\s*)cs_oauth_state=([^;]+)/);

  if (!code || !state || !stateMatch || stateMatch[1] !== state) {
    return new Response("Invalid OAuth state. Please try signing in again.", { status: 400 });
  }

  const tokenResp = await fetch("https://github.com/login/oauth/access_token", {
    method: "POST",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify({
      client_id: env.GITHUB_CLIENT_ID,
      client_secret: env.GITHUB_CLIENT_SECRET,
      code,
      redirect_uri: `${url.origin}/api/auth/callback`,
    }),
  });
  const tokenData = await tokenResp.json();
  if (!tokenData.access_token) {
    return new Response("GitHub sign-in failed. Please try again.", { status: 401 });
  }

  const userResp = await fetch("https://api.github.com/user", {
    headers: {
      Authorization: `Bearer ${tokenData.access_token}`,
      "User-Agent": "case.science",
      Accept: "application/vnd.github+json",
    },
  });
  const user = await userResp.json();
  if (!user.login) {
    return new Response("Could not load GitHub profile.", { status: 502 });
  }

  const sealed = await sealSession(
    {
      login: user.login,
      name: user.name || user.login,
      avatar_url: user.avatar_url || "",
      token: tokenData.access_token,
    },
    env.SESSION_SECRET
  );

  const headers = new Headers({ Location: `${url.origin}/#take-part` });
  headers.append("Set-Cookie", sessionCookieHeader(sealed));
  headers.append("Set-Cookie", "cs_oauth_state=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0");
  return new Response(null, { status: 302, headers });
}
