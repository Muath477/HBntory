const questionForm = document.getElementById("question-form");
const questionInput = document.getElementById("question");
const askButton = document.getElementById("ask-button");
const waitingLine = document.getElementById("waiting");
const errorLine = document.getElementById("error");
const answerBox = document.getElementById("answer");

const QUERY_URL = "http://localhost:8100/query";
const WAIT_LIMIT_MILLISECONDS = 60000;
const SERVICE_DOWN_MESSAGE = "The assistant is not answering right now. Try again in a moment.";

function setWaitingState(isWaiting) {
  askButton.disabled = isWaiting;
  waitingLine.hidden = !isWaiting;
}

function clearPreviousAnswer() {
  errorLine.textContent = "";
  answerBox.textContent = "";
}

function showError(message) {
  clearPreviousAnswer();
  errorLine.textContent = message;
}

function showAnswer(reply) {
  clearPreviousAnswer();
  answerBox.textContent = reply.answer;
}

async function askAssistantAndShowReply(question) {
  const response = await fetch(QUERY_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question: question }),
    signal: AbortSignal.timeout(WAIT_LIMIT_MILLISECONDS),
  });
  const reply = await response.json();
  if (response.ok && typeof reply.answer === "string") {
    showAnswer(reply);
  } else if (typeof reply.message === "string") {
    showError(reply.message);
  } else {
    showError(SERVICE_DOWN_MESSAGE);
  }
}

async function sendQuestion(event) {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (question === "") {
    showError("Write a question first.");
    return;
  }
  clearPreviousAnswer();
  setWaitingState(true);
  try {
    await askAssistantAndShowReply(question);
  } catch (error) {
    showError(SERVICE_DOWN_MESSAGE);
  } finally {
    setWaitingState(false);
  }
}

questionForm.addEventListener("submit", sendQuestion);
