import { unsealSession } from "../../_lib/session.js";

export async function onRequestGet({ request, env }) {
  const oauthConfigured = Boolean(env.GITHUB_CLIENT_ID && env.GITHUB_CLIENT_SECRET && env.SESSION_SECRET);
  const session = await unsealSession(request.headers.get("cookie") || "", env.SESSION_SECRET);
  if (!session) {
    return Response.json({ authenticated: false, oauth_configured: oauthConfigured });
  }
  return Response.json({
    authenticated: true,
    oauth_configured: oauthConfigured,
    login: session.login,
    name: session.name,
    avatar_url: session.avatar_url,
  });
}
