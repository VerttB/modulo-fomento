import type { Bolsa } from "../core/entities/bolsa";
import type { PessoaComBolsas } from "../core/entities/pessoa";
import type { Pesquisador } from "../core/entities/pesquisador";
import type { PaginatedResponse } from "../core/types/common";
import { getScholarshipsForResearchers } from "./bolsas";
import { getResearcher, getResearchersPage } from "./pesquisadores";

function withScholarships(pesquisador: Pesquisador, bolsas: Bolsa[]): PessoaComBolsas {
  return {
    ...pesquisador,
    bolsas,
    totalBolsas: bolsas.length,
    modalidades: [...new Set(bolsas.map((bolsa) => bolsa.modalidade)
      .filter((modalidade): modalidade is string => Boolean(modalidade)))],
    statuses: [...new Set(bolsas.map((bolsa) => bolsa.status))],
  };
}

export async function getPeoplePage(
  page: number,
  size: number,
  search = "",
  signal?: AbortSignal,
): Promise<PaginatedResponse<PessoaComBolsas>> {
  const pesquisadores = await getResearchersPage(page, size, search, signal);
  const bolsas = await getScholarshipsForResearchers(
    pesquisadores.items.map(({ id }) => id), signal,
  );
  const porPesquisador = new Map<string, Bolsa[]>();
  for (const bolsa of bolsas) {
    const history = porPesquisador.get(bolsa.pesquisador_id) ?? [];
    history.push(bolsa);
    porPesquisador.set(bolsa.pesquisador_id, history);
  }
  return {
    ...pesquisadores,
    items: pesquisadores.items.map((pesquisador) => withScholarships(
      pesquisador, porPesquisador.get(pesquisador.id) ?? [],
    )),
  };
}

export async function getPersonProfile(
  id: string,
  signal?: AbortSignal,
): Promise<PessoaComBolsas> {
  const [pesquisador, bolsas] = await Promise.all([
    getResearcher(id, signal),
    getScholarshipsForResearchers([id], signal),
  ]);
  return withScholarships(pesquisador, bolsas);
}
