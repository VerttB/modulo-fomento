function periodLabel(bolsa) {
  const start = bolsa.quando_iniciou?.slice(0, 4);
  // A participação termina na saída do pesquisador ou no encerramento da bolsa.
  const endDate = [bolsa.data_saida_pesquisador, bolsa.quando_terminou].filter(Boolean).sort()[0];
  const end = endDate?.slice(0, 4);
  if (!start && !end) return "Período não informado";
  return start === end ? start : `${start || "?"}–${end || "?"}`;
}

export default function PersonScholarships({ bolsas }) {
  const groups = new Map();
  const ordered = [...bolsas].sort((a, b) => (b.quando_iniciou || "").localeCompare(a.quando_iniciou || ""));
  for (const bolsa of ordered) {
    const modalidade = bolsa.modalidade?.trim() || "Modalidade não informada";
    const periods = groups.get(modalidade) || [];
    periods.push(bolsa);
    groups.set(modalidade, periods);
  }
  if (!groups.size) return null;
  return <div className="person-scholarships" aria-label="Modalidades e períodos das bolsas">
    {[...groups].slice(0, 2).map(([modalidade, periods]) => (
      <div className="person-tag person-scholarship-modality" key={modalidade}>
        {modalidade} · {periods.map((bolsa, index) => <span key={bolsa.id}>
          {index > 0 && ", "}<span className="person-scholarship-period">{periodLabel(bolsa)}</span>
        </span>)}
      </div>
    ))}
    {groups.size > 2 && <span className="person-tag more">+{groups.size - 2} modalidade{groups.size > 3 ? "s" : ""}</span>}
  </div>;
}
