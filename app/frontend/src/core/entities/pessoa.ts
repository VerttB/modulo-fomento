import type { Bolsa, BolsaStatus } from "./bolsa";
import type { Pesquisador } from "./pesquisador";

/** Pesquisador com seu histórico de registros de bolsas não descartados. */
export interface PessoaComBolsas extends Pesquisador {
  bolsas: Bolsa[];
  totalBolsas: number;
  modalidades: string[];
  statuses: BolsaStatus[];
}
