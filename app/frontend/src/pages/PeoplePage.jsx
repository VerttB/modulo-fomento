import { Search, X, Filter, ChevronDown } from "lucide-react";
import { useEffect, useState, useCallback, useRef } from "react";
import { getPeoplePage, fetchResearcherImage } from "@/services/pessoas.js";
import PersonCard from "../componentes/ui/PersonCard.jsx";
import Pagination from "../componentes/ui/Pagination.jsx";
import EmptyState from "../componentes/ui/EmptyState.jsx";
import PanelHeader from "../componentes/ui/PanelHeader.jsx";

export default function PeoplePage({ onSelectPerson }) {
  const [page, setPage] = useState(1);
  const [searchDraft, setSearchDraft] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [data, setData] = useState(null);
  const [state, setState] = useState("loading");
  const [error, setError] = useState("");
  
  // Filtros avançados
  const [filters, setFilters] = useState({
    nome: "",
    cidade: "",
    modalidade: "",
    instituicao: "",
    status: "",
  });
  const [showAdvanced, setShowAdvanced] = useState(false);
  const dropdownRef = useRef(null);

  const load = useCallback(async () => {
    console.log('load called with:', { page, filters, searchTerm });
    setState("loading");
    setError("");
    try {
      // Combina todos os filtros em um termo de busca
      const terms = Object.values(filters).filter(Boolean);
      const combinedTerm = terms.join(" ") || searchTerm;
      console.log('calling getPeoplePage with combinedTerm:', combinedTerm);
      const resp = await getPeoplePage(page, 12, combinedTerm);
      
      // Busca as imagens para cada pessoa
      if (resp.items && resp.items.length > 0) {
        const peopleWithImages = await Promise.all(
          resp.items.map(async (person) => {
            const fotoUrl = await fetchResearcherImage(person.id);
            return { ...person, foto_url: fotoUrl };
          })
        );
        resp.items = peopleWithImages;
      }
      
      setData(resp);
      setState("ready");
    } catch (e) {
      if (e.name !== "AbortError") {
        setError(e.message || "Erro ao carregar bolsistas");
        setState("error");
      }
    }
  }, [page, filters, searchTerm]);

  useEffect(() => {
    load();
  }, [load]);

  const handleSearch = (e) => {
    e.preventDefault();
    const term = searchDraft.trim();
    console.log('handleSearch called, searchDraft:', term);
    setSearchTerm(term);
    setPage(1);
    // Force load to run with new term
    setTimeout(() => {
      load();
    }, 0);
  };

  const handleSearchChange = (e) => setSearchDraft(e.target.value);

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }));
    setPage(1);
  };

  const clearAllFilters = () => {
    setFilters({ nome: "", cidade: "", modalidade: "", instituicao: "", status: "" });
    setSearchDraft("");
    setSearchTerm("");
    setPage(1);
  };

  const hasActiveFilters = Object.values(filters).some(Boolean) || searchTerm;
  const showSubmit = !(searchTerm || searchDraft);

  return (
    <section className="people-page">
      <PanelHeader title="Bolsistas" subtitle="Pesquisadores e bolsistas da rede de fomento" action="">
        {/* Busca principal */}
        <div className="people-search">
          <label htmlFor="people-search" className="sr-only">Buscar bolsistas</label>
          <div className="search-input-wrap">
            <Search size={18} aria-hidden="true" />
            <input
              id="people-search"
              type="search"
              value={searchDraft}
              onChange={handleSearchChange}
              placeholder="Buscar por nome, cidade, modalidade, instituição…"
              aria-label="Buscar bolsistas"
            />
            <div className="search-input-buttons">
              {showSubmit && (
                <button type="button" className="search-submit" onClick={handleSearch} aria-label="Buscar">
                  <Search size={18} aria-hidden="true" />
                </button>
              )}
              {(searchTerm || searchDraft) && (
                <button type="button" className="search-clear" onClick={() => { setSearchDraft(""); setSearchTerm(""); setPage(1); }} aria-label="Limpar busca">✕</button>
              )}
            </div>
          </div>
        </div>

        {/* Filtros avançados */}
        <div className="advanced-filters-toggle">
          <button 
            type="button" 
            className={`filter-toggle-btn ${showAdvanced ? "open" : ""}`}
            onClick={() => setShowAdvanced(!showAdvanced)}
            aria-expanded={showAdvanced}
            aria-controls="advanced-filters"
          >
            <Filter size={16} aria-hidden="true" />
            <span>Filtros</span>
            <ChevronDown size={14} aria-hidden="true" />
          </button>

          <div 
            id="advanced-filters" 
            className={`advanced-filters-panel ${showAdvanced ? "open" : ""}`}
            role="region" 
            aria-label="Filtros avançados"
            ref={dropdownRef}
          >
            <div className="filter-row">
              <div className="filter-field">
                <label htmlFor="filter-nome">Nome</label>
                <input
                  id="filter-nome"
                  type="text"
                  value={filters.nome}
                  onChange={(e) => handleFilterChange("nome", e.target.value)}
                  placeholder="Nome do pesquisador"
                />
              </div>
              <div className="filter-field">
                <label htmlFor="filter-cidade">Cidade</label>
                <input
                  id="filter-cidade"
                  type="text"
                  value={filters.cidade}
                  onChange={(e) => handleFilterChange("cidade", e.target.value)}
                  placeholder="Cidade"
                />
              </div>
            </div>
            <div className="filter-row">
              <div className="filter-field">
                <label htmlFor="filter-modalidade">Modalidade</label>
                <input
                  id="filter-modalidade"
                  type="text"
                  value={filters.modalidade}
                  onChange={(e) => handleFilterChange("modalidade", e.target.value)}
                  placeholder="Modalidade da bolsa"
                />
              </div>
              <div className="filter-field">
                <label htmlFor="filter-instituicao">Instituição</label>
                <input
                  id="filter-instituicao"
                  type="text"
                  value={filters.instituicao}
                  onChange={(e) => handleFilterChange("instituicao", e.target.value)}
                  placeholder="Instituição"
                />
              </div>
            </div>
            <div className="filter-row">
              <div className="filter-field">
                <label htmlFor="filter-status">Status</label>
                <input
                  id="filter-status"
                  type="text"
                  value={filters.status}
                  onChange={(e) => handleFilterChange("status", e.target.value)}
                  placeholder="Status (APROVADO, PENDENTE, etc.)"
                />
              </div>
            </div>
            {hasActiveFilters && (
              <button type="button" className="clear-all-filters" onClick={clearAllFilters}>
                Limpar todos os filtros
              </button>
            )}
          </div>
        </div>
      </PanelHeader>

      {state === "loading" && <EmptyState message="Carregando bolsistas…" />}
      {state === "error" && <div className="api-error" role="alert"><span>{error}</span><button onClick={load}>Tentar novamente</button></div>}

      {state === "ready" && data && (
        <>
          <div className="people-grid" role="list" aria-label="Lista de bolsistas">
            {data.items.length === 0 ? (
              <EmptyState message="Nenhum bolsista encontrado para os filtros atuais." />
            ) : (
              data.items.map((person) => (
                <PersonCard
                  key={person.id}
                  person={person}
                  bolsas={person.bolsas}
                  onClick={() => onSelectPerson?.(person)}
                />
              ))
            )}
          </div>
          {data.pages > 1 && <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />}
        </>
      )}
    </section>
  );
}