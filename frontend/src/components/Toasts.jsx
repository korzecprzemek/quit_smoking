// Short-lived messages: rewards ("+10 XP", new badges) and errors.
function Toasts({ toasts }) {
  return (
    <div className="toasts" aria-live="polite">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className={`toast${toast.kind === "error" ? " is-error" : ""}`}
          role={toast.kind === "error" ? "alert" : "status"}
        >
          {toast.lines.map((line) => (
            <span key={line}>{line}</span>
          ))}
        </div>
      ))}
    </div>
  );
}

export default Toasts;
