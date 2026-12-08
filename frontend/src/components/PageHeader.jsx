import { ArrowLeft } from "lucide-react";
import { useNavigate } from "react-router";

// Title row for the secondary pages, with a way back to the dashboard.
function PageHeader({ title, subtitle }) {
  const navigate = useNavigate();
  return (
    <header className="page-header">
      <button
        type="button"
        className="icon-button"
        aria-label="Wróć do ekranu głównego"
        onClick={() => navigate("/")}
      >
        <ArrowLeft size={22} aria-hidden="true" />
      </button>
      <div>
        <h1>{title}</h1>
        {subtitle && <p className="subtitle">{subtitle}</p>}
      </div>
    </header>
  );
}

export default PageHeader;
