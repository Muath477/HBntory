const BACKOFFICE_API_URL = `http://${window.location.hostname}:5000`;
const LOGIN_SESSION_KEY = "hbntory:backoffice-session";

function saveLoginToken(token, role, branchId) {
  sessionStorage.setItem(LOGIN_SESSION_KEY, JSON.stringify({
    token, role, branchId,
  }));
}

function readLoginSession() {
  const value = sessionStorage.getItem(LOGIN_SESSION_KEY);
  if (value === null) return null;
  try {
    return JSON.parse(value);
  } catch (error) {
    clearLoginToken();
    return null;
  }
}

function readLoginToken() {
  return readLoginSession()?.token ?? null;
}

function clearLoginToken() {
  sessionStorage.removeItem(LOGIN_SESSION_KEY);
}

function goToPageByRole(role) {
  if (role === "admin") window.location.href = "users.html";
  else if (role === "common") window.location.href = "stock.html";
  else window.location.href = "login.html";
}

function sendRequestWithToken(method, path, body) {
  const headers = {};
  const token = path === "/api/login" ? null : readLoginToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  return fetch(`${BACKOFFICE_API_URL}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(10000),
  });
}
