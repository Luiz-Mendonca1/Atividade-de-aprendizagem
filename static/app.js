const quizForm = document.querySelector("#quiz-form");
const destroyForm = document.querySelector(".destroy-form");

if (quizForm) {
  const questions = Array.from(quizForm.querySelectorAll("[data-question]"));
  const progress = document.querySelector("#quiz-progress");
  const count = document.querySelector("#progress-count");

  function updateProgress() {
    const answered = questions.filter((question) =>
      question.querySelector('input[type="radio"]:checked')
    ).length;
    progress.value = answered;
    count.textContent = `${answered} de ${questions.length}`;
  }

  quizForm.addEventListener("change", updateProgress);
  updateProgress();
}

if (destroyForm) {
  destroyForm.addEventListener("submit", (event) => {
    const button = destroyForm.querySelector("[data-confirm]");
    if (button && !window.confirm(button.dataset.confirm)) {
      event.preventDefault();
    }
  });
}

const isProfessorDashboard = window.location.pathname === "/professor";

if (isProfessorDashboard) {
  let doomSequence = "";

  document.addEventListener("keydown", (event) => {
    const activeElement = document.activeElement;
    const hasFieldFocused = activeElement && (
      activeElement.matches("input, textarea, select") ||
      activeElement.isContentEditable
    );

    if (hasFieldFocused || event.ctrlKey || event.metaKey || event.altKey) {
      doomSequence = "";
      return;
    }

    if (event.key.length !== 1) return;

    doomSequence = (doomSequence + event.key.toLowerCase()).slice(-4);

    if (doomSequence === "doom") {
      doomSequence = "";
      window.location.href = "/professor/easter-egg";
    }
  });
}
