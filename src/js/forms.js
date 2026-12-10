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

// Forms marked [data-mailto] open the visitor's email app with the message filled in.
function initMailtoForms() {
  document.querySelectorAll("[data-mailto]").forEach((form) => {
    const status = form.querySelector(".form-status");
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      let firstInvalid = null;
      form.querySelectorAll("[required]").forEach((field) => {
        const bad = !field.value.trim();
        field.toggleAttribute("aria-invalid", bad);
        if (bad && !firstInvalid) firstInvalid = field;
      });
      if (firstInvalid) {
        if (status) { status.textContent = "Please fill in your name and message."; status.className = "form-status is-error"; }
        firstInvalid.focus();
        return;
      }
      const name = form.elements.name.value.trim();
      const topic = form.elements.topic ? form.elements.topic.value : "Message";
      const message = form.elements.message.value.trim();
      const subject = `${topic} from ${name}`;
      const body = `${message}\n\n${name}`;
      window.location.href = `mailto:${form.dataset.mailto}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
      if (status) { status.textContent = "Your email app should open now. If it doesn't, email me directly at the address above."; status.className = "form-status is-success"; }
    });
  });
}

export function initForms() {
  initMailtoForms();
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
