import { Navigate, useParams } from "react-router";
import PageHeader from "../PageHeader";
import RelapseForm from "../RelapseForm";
import { registerRelapse } from "../../services/api";

// Registering a relapse outside the SOS flow (route /relapse/:substanceId).
function RelapseView({ substances, run, onDone }) {
  const { substanceId } = useParams();
  const substance = substances.find((item) => String(item.id) === substanceId);
  if (!substance) return <Navigate to="/" replace />;

  async function handleSubmit(payload) {
    const result = await run(() => registerRelapse(substance.id, payload), {
      success: "Zapisane. Licznik startuje od nowa – rekord zostaje.",
    });
    if (result) onDone();
    return result;
  }

  return (
    <main className="App">
      <div className="page">
        <PageHeader title="Zgłoś wpadkę" subtitle={substance.name} />
        <section className="card">
          <RelapseForm onSubmit={handleSubmit} onCancel={onDone} />
        </section>
      </div>
    </main>
  );
}

export default RelapseView;
