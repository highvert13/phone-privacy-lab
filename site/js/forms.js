// Progressive enhancement for forms marked [data-ajax-form]: validate, submit with fetch, report status.
// Without JS the form posts normally to its action.
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function fieldError(field) {
  if (field.type === "checkbox") return field.checked ? "" : "Please confirm the consent box.";
  const value = field.value.trim();
  if (!value) return "Please fill in all required fields.";
  if (field.type === "email" && !EMAIL_RE.test(value)) return "Enter a valid email address.";
  return "";
}

export function initForms() {
  document.querySelectorAll("[data-ajax-form]").forEach((form) => {
    const status = form.querySelector(".form-status");
    const submit = form.querySelector('[type="submit"]');
    const successText = form.dataset.success || "Thanks. Your message was sent.";

    const setStatus = (text, kind) => {
      if (!status) return;
      status.textContent = text;
      status.classList.toggle("is-error", kind === "error");
      status.classList.toggle("is-success", kind === "success");
    };

    form.addEventListener("submit", async (event) => {
      event.preventDefault();

      let firstInvalid = null;
      let message = "";
      form.querySelectorAll("[required]").forEach((field) => {
        const error = fieldError(field);
        field.toggleAttribute("aria-invalid", Boolean(error));
        if (error && !firstInvalid) {
          firstInvalid = field;
          message = error;
        }
      });
      if (firstInvalid) {
        setStatus(message, "error");
        firstInvalid.focus();
        return;
      }

      submit.disabled = true;
      setStatus("Sending...", null);

      try {
        const response = await fetch(form.action, {
          method: form.method || "POST",
          body: new FormData(form),
          headers: { Accept: "application/json" },
        });
        if (!response.ok) throw new Error(String(response.status));
        form.reset();
        setStatus(successText, "success");
      } catch {
        setStatus("Something went wrong. Please try again later.", "error");
      } finally {
        submit.disabled = false;
      }
    });
  });
}
