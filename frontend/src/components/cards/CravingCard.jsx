// The home-screen entry point to the SOS flow.
function CravingCard({ cravingsSurvived, onStart }) {
  return (
    <section className="card craving-card">
      <h2>Masz ochotę?</h2>

      <button type="button" className="btn-lg btn-sos" onClick={onStart}>
        SOS – pomóż mi teraz
      </button>

      <p className="muted">
        Pokonane głody: <strong>{cravingsSurvived}</strong>
      </p>
    </section>
  );
}

export default CravingCard;
