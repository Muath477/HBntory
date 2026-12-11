const loginForm = document.getElementById("login-form");
const loginButton = document.getElementById("login-button");
const loginError = document.getElementById("login-error");

function showLoginError(message) {
  loginError.textContent = message;
  loginError.hidden = !message;
}

async function submitLogin(event) {
  event.preventDefault();
  if (loginButton.disabled) return;
  showLoginError("");
  loginButton.disabled = true;
  loginButton.textContent = "Signing in…";
  try {
    await authenticate();
  } catch (error) {
    showLoginError("Could not sign in. Please try again.");
  } finally {
    loginButton.disabled = false;
    loginButton.textContent = "Sign in";
  }
}

async function authenticate() {
  const username = loginForm.elements.username.value.trim();
  const password = loginForm.elements.password.value;
  if (!username || !password) {
    showLoginError("Enter your username and password.");
    return;
  }
  const response = await sendRequestWithToken("POST", "/api/login", { username, password });
  const reply = await response.json();
  if (!response.ok) {
    showLoginError(reply.message || "Could not sign in. Please try again.");
    return;
  }
  if (typeof reply.token !== "string" || !reply.token || !["admin", "common"].includes(reply.role)) {
    throw new Error("Unexpected login response.");
  }
  saveLoginToken(reply.token, reply.role, reply.branch_id);
  goToPageByRole(reply.role);
}

loginForm.addEventListener("submit", submitLogin);
