const pageMessage = document.getElementById("message");
const usersRows = document.getElementById("users-rows");
const noUsersLine = document.getElementById("no-users");
const newUserForm = document.getElementById("new-user-form");
const editUserForm = document.getElementById("edit-user-form");
const newBranchForm = document.getElementById("new-branch-form");
let branchNameById = new Map();

function showMessage(text) {
  pageMessage.textContent = text;
}

function logOut() {
  clearLoginToken();
  window.location.href = "login.html";
}

function leavePageWhenNotAllowed(response) {
  if (response.status === 401) {
    logOut();
    return true;
  }
  if (response.status === 403) {
    goToPageByRole("common");
    return true;
  }
  return false;
}

async function sendAdminRequest(method, path, body) {
  try {
    const response = await sendRequestWithToken(method, path, body);
    if (leavePageWhenNotAllowed(response)) return null;
    let reply = {};
    if (response.status !== 204) {
      reply = await response.json();
    }
    if (!response.ok) {
      showMessage(reply.message);
      return null;
    }
    showMessage("");
    return reply;
  } catch (error) {
    showMessage("The service is not answering. Try again in a moment.");
    return null;
  }
}

async function loadBranchesList() {
  const branches = await sendAdminRequest("GET", "/api/branches");
  if (branches === null) return;
  branchNameById = new Map();
  for (const branch of branches) {
    branchNameById.set(branch.id, branch.name);
  }
  for (const form of [newUserForm, editUserForm]) {
    const branchSelect = form.elements.branch_id;
    const chosenBranchId = branchSelect.value;
    branchSelect.replaceChildren();
    for (const branch of branches) {
      branchSelect.append(new Option(branch.name, branch.id));
    }
    if (chosenBranchId !== "") branchSelect.value = chosenBranchId;
  }
}

function createButton(label, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.addEventListener("click", onClick);
  return button;
}

function createUserRow(user) {
  const row = document.createElement("tr");
  row.insertCell().textContent = user.username;
  row.insertCell().textContent = branchNameById.get(user.branch_id);
  row.insertCell().append(
    createButton("Edit", () => showEditForm(user)),
    createButton("Delete", () => confirmAndDeleteUser(user)),
  );
  return row;
}

async function loadUsersList() {
  const users = await sendAdminRequest("GET", "/api/users");
  if (users === null) return;
  usersRows.replaceChildren();
  for (const user of users) {
    if (user.role === "common") usersRows.append(createUserRow(user));
  }
  noUsersLine.hidden = usersRows.children.length > 0;
}

function showEditForm(user) {
  editUserForm.dataset.userId = user.id;
  editUserForm.elements.username.value = user.username;
  editUserForm.elements.branch_id.value = user.branch_id;
  editUserForm.elements.password.value = "";
  editUserForm.hidden = false;
}

async function saveFormToApi(form, method, path, body) {
  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
  const reply = await sendAdminRequest(method, path, body);
  button.disabled = false;
  if (reply === null) return false;
  form.reset();
  return true;
}

function readUserFields(form) {
  return {
    username: form.elements.username.value.trim(),
    branch_id: Number(form.elements.branch_id.value),
  };
}

async function submitNewUser(event) {
  event.preventDefault();
  const body = readUserFields(newUserForm);
  body.password = newUserForm.elements.password.value;
  const saved = await saveFormToApi(newUserForm, "POST", "/api/users", body);
  if (saved) await loadUsersList();
}

async function submitUserChanges(event) {
  event.preventDefault();
  const body = readUserFields(editUserForm);
  if (editUserForm.elements.password.value !== "") {
    body.password = editUserForm.elements.password.value;
  }
  const path = `/api/users/${editUserForm.dataset.userId}`;
  const saved = await saveFormToApi(editUserForm, "PATCH", path, body);
  if (!saved) return;
  editUserForm.hidden = true;
  await loadUsersList();
}

async function confirmAndDeleteUser(user) {
  if (!window.confirm(`Delete the user ${user.username}?`)) return;
  const reply = await sendAdminRequest("DELETE", `/api/users/${user.id}`);
  if (reply === null) return;
  if (editUserForm.dataset.userId === String(user.id)) editUserForm.hidden = true;
  await loadUsersList();
}

async function submitNewBranch(event) {
  event.preventDefault();
  const body = {
    name: newBranchForm.elements.name.value,
    address: newBranchForm.elements.address.value,
  };
  const saved = await saveFormToApi(newBranchForm, "POST", "/api/branches", body);
  if (saved) await loadBranchesList();
}

async function openUsersPage() {
  if (!readLoginToken()) {
    logOut();
    return;
  }
  await loadBranchesList();
  await loadUsersList();
}

newUserForm.addEventListener("submit", submitNewUser);
editUserForm.addEventListener("submit", submitUserChanges);
newBranchForm.addEventListener("submit", submitNewBranch);
document.getElementById("logout-button").addEventListener("click", logOut);
openUsersPage();
