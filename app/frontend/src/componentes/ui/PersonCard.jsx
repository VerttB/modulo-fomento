import { GraduationCap, MapPin, Award, Calendar, Users, ExternalLink } from "lucide-react";
import { formatNumber } from "../../utils/format.js";

/**
 * Card de pessoa estilo SIMCC - combina info do pesquisador + suas bolsas
 * 
 * FOTO DO LATTES: 
 * - A API retorna `person.lattes` com o ID do Lattes (ex: "0137887077937605")
 * - O Lattes público não expõe a foto diretamente na página HTML
 * - O SIMCC provavelmente usa endpoint interno CNPq ou API privada
 * - Quando a API retornar `person.foto` ou `person.foto_url`, trocar a lógica abaixo
 * 
 * TODO: Quando a API retornar foto do Lattes, trocar avatarUrl para:
 *   const avatarUrl = person.foto || person.foto_url || `https://api.dicebear.com/7.x/avataaars/svg?seed=${encodeURIComponent(person.id)}&backgroundColor=transparent`;
 */
export default function PersonCard({ person, bolsas = [], onClick }) {
  const initials = (name) =>
    name?.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0]).join("").toUpperCase() || "?";

  // Avatar usando DiceBear (avataaars) com seed baseada no ID da pessoa
  // TODO: Substituir por foto real do Lattes quando API disponibilizar
  const avatarSeed = person.id || person.nome || "unknown";
  const avatarUrl = `https://api.dicebear.com/7.x/avataaars/svg?seed=${encodeURIComponent(avatarSeed)}&backgroundColor=transparent`;

  const modalidades = [...new Set(bolsas.map((b) => b.modalidade).filter(Boolean))];
  const modalidadeTags = modalidades.slice(0, 3).map((m) => (
    <span key={m} className="person-tag">{m}</span>
  ));

  const anos = [...new Set(bolsas.map((b) => b.quando_iniciou).filter(Boolean))].sort((a, b) => Number(b) - Number(a));
  const anoInicio = anos[0];
  const anoFim = anos[anos.length - 1];
  const periodo = anoInicio && anoFim ? (anoInicio === anoFim ? anoInicio : `${anoInicio}–${anoFim}`) : anoInicio || "—";

  const statuses = [...new Set(bolsas.map((b) => b.status).filter(Boolean))];
  const statusTags = statuses.slice(0, 2).map((s) => (
    <span key={s} className={`person-tag status-${s.toLowerCase()}`}>{s}</span>
  ));

  return (
    <article className="person-card" onClick={onClick} tabIndex={0} role="button" onKeyDown={(e) => e.key === "Enter" && onClick?.()}>
      <div className="person-header">
        <div className="person-avatar" aria-hidden="true">
          <img 
            src={avatarUrl} 
            alt="" 
            className="person-avatar-img"
            loading="lazy"
            onError={(e) => {
              e.target.style.display = 'none';
              e.target.nextElementSibling.style.display = 'grid';
            }}
          />
          <span className="person-avatar-fallback" style={{ display: 'none' }}>{initials(person.nome)}</span>
        </div>
        <div className="person-main">
          <h3 className="person-name">{person.nome || "Nome não informado"}</h3>
          <p className="person-lattes">
            {person.lattes && <a href={person.lattes} target="_blank" rel="noopener noreferrer" onClick={(e) => e.stopPropagation()}><ExternalLink size={12} aria-hidden="true" /> Lattes</a>}
          </p>
        </div>
      </div>

      <div className="person-details">
        {person.cidade && (
          <div className="person-detail"><MapPin size={14} aria-hidden="true" /> {person.cidade}</div>
        )}
        {person.territorio_identidade?.nome && (
          <div className="person-detail"><MapPin size={14} aria-hidden="true" /> {person.territorio_identidade.nome}</div>
        )}
        {bolsas.length > 0 && (
          <div className="person-detail"><Users size={14} aria-hidden="true" /> {bolsas.length} bolsa{bolsas.length > 1 ? "s" : ""}</div>
        )}
        {periodo !== "—" && (
          <div className="person-detail"><Calendar size={14} aria-hidden="true" /> {periodo}</div>
        )}
      </div>

      {modalidadeTags.length > 0 && (
        <div className="person-tags">
          {modalidadeTags}
          {modalidades.length > 3 && <span className="person-tag more">+{modalidades.length - 3}</span>}
        </div>
      )}

      {statusTags.length > 0 && (
        <div className="person-status-tags">
          {statusTags}
        </div>
      )}
    </article>
  );
}