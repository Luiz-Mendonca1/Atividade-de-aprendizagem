const quizForm = document.querySelector("#quiz-form");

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

const loginForm = document.querySelector("#login-form");

if (loginForm) {
  const fields = Array.from(
    loginForm.querySelectorAll("[data-validation-message]")
  );
  loginForm.noValidate = true;

  function clearFieldError(field) {
    const error = field.parentElement.querySelector(".input-error");
    error.textContent = "";
    error.hidden = true;
    field.setAttribute("aria-invalid", "false");
  }

  function showFieldError(field) {
    const error = field.parentElement.querySelector(".input-error");
    error.textContent = field.dataset.validationMessage;
    error.hidden = false;
    field.setAttribute("aria-invalid", "true");
  }

  fields.forEach((field) => {
    field.addEventListener("input", () => {
      if (!field.validity.valueMissing) {
        clearFieldError(field);
      }
    });
  });

  loginForm.addEventListener("submit", (event) => {
    const firstInvalidField = fields.find(
      (field) => field.validity.valueMissing
    );
    fields.forEach(clearFieldError);

    if (firstInvalidField) {
      showFieldError(firstInvalidField);
      event.preventDefault();
      firstInvalidField.focus();
    }
  });
}
