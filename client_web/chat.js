const questionForm = document.getElementById("question-form");
const questionInput = document.getElementById("question");
const askButton = document.getElementById("ask-button");
const charactersLeftLine = document.getElementById("characters-left");
const sampleList = document.getElementById("sample-list");
const restingBlock = document.getElementById("resting");
const waitingBlock = document.getElementById("waiting");
const answerCard = document.getElementById("answer-card");
const answerBox = document.getElementById("answer");
const traceLine = document.getElementById("trace");
const errorLine = document.getElementById("error");

const QUERY_URL = "http://localhost:8100/query";
const WAIT_LIMIT_MILLISECONDS = 60000;
const QUESTION_LIMIT = 500;
const SERVICE_DOWN_MESSAGE =
  "We cannot reach the answering service right now. Your question was not lost, so send it again in a moment.";
const SAMPLE_QUESTIONS = [
  "Give me details about product HB-LAP-1001.",
  "Which branch has stock of HB-KBD-4101?",
  "What products can I find in branch Lyon?",
  "I want 3 units of HB-LAP-1001 and 2 of HB-KBD-4101. Which branch should I visit?",
];

function hideEveryReplyBlock() {
  restingBlock.hidden = true;
  waitingBlock.hidden = true;
  answerCard.hidden = true;
  errorLine.hidden = true;
}

function showWaitingBlock() {
  hideEveryReplyBlock();
  waitingBlock.hidden = false;
}

function showErrorMessage(message) {
  hideEveryReplyBlock();
  errorLine.textContent = message;
  errorLine.hidden = false;
}

function describeToolCalls(toolCalls) {
  if (!Array.isArray(toolCalls)) {
    return "";
  }
  const names = [];
  for (const call of toolCalls) {
    if (typeof call === "string") {
      names.push(call);
    } else if (call !== null && typeof call.name === "string") {
      names.push(call.name);
    }
  }
  if (names.length === 0) {
    return "";
  }
  return "tools used: " + names.join(" -> ");
}

function showAnswerCard(reply) {
  hideEveryReplyBlock();
  answerBox.textContent = reply.answer;
  const trace = describeToolCalls(reply.tool_calls);
  traceLine.textContent = trace;
  traceLine.hidden = trace === "";
  answerCard.hidden = false;
}

function setAskingState(isAsking) {
  askButton.disabled = isAsking;
  askButton.textContent = isAsking ? "Asking..." : "Ask";
}

function countCharactersLeft() {
  const left = QUESTION_LIMIT - questionInput.value.length;
  charactersLeftLine.textContent = left + " characters left";
}

function fillQuestionFromSample(question) {
  questionInput.value = question;
  countCharactersLeft();
  questionInput.focus();
}

function buildSampleButtons() {
  for (const question of SAMPLE_QUESTIONS) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = question;
    button.addEventListener("click", () => fillQuestionFromSample(question));
    sampleList.append(button);
  }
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
    showAnswerCard(reply);
  } else if (typeof reply.message === "string") {
    showErrorMessage(reply.message);
  } else {
    showErrorMessage(SERVICE_DOWN_MESSAGE);
  }
}

async function sendQuestion(event) {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (question === "") {
    showErrorMessage("Type a question first, or pick one of the four on the side.");
    return;
  }
  showWaitingBlock();
  setAskingState(true);
  try {
    await askAssistantAndShowReply(question);
  } catch (error) {
    showErrorMessage(SERVICE_DOWN_MESSAGE);
  } finally {
    setAskingState(false);
  }
}

questionForm.addEventListener("submit", sendQuestion);
questionInput.addEventListener("input", countCharactersLeft);
buildSampleButtons();
countCharactersLeft();
