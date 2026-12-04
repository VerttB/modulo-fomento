import { API_BASE, requestJson } from "./http";

const MAX_IDS_PER_REQUEST = 10; // API limit for pesquisador_id parameter

async function fetchBolsasForIds(ids, signal) {
  const chunks = [];
  for (let i = 0; i < ids.length; i += MAX_IDS_PER_REQUEST) {
    chunks.push(ids.slice(i, i + MAX_IDS_PER_REQUEST));
  }

  const allBolsas = [];
  for (const chunk of chunks) {
    const params = new URLSearchParams({
      page: "1",
      size: "100",
      pesquisador_id: chunk.join(","),
    });
    const resp = await requestJson(
      `${API_BASE}/bolsas/?${params.toString()}`,
      signal
    );
    allBolsas.push(...(resp.items || []));
  }
  return allBolsas;
}

/** Busca pesquisadores com suas bolsas vinculadas */
export async function getPeoplePage(
  page,
  size,
  search = "",
  signal
) {
  const params = new URLSearchParams({ page: String(page), size: String(size) });
  if (search.trim()) params.set("termo", search.trim());

  // Busca pesquisadores
  const pesquisadoresResp = await requestJson(
    `${API_BASE}/pesquisadores/?${params.toString()}`,
    signal
  );

  if (!pesquisadoresResp.items.length) {
    return { ...pesquisadoresResp, items: [] };
  }

  // Busca bolsas para esses pesquisadores (em lotes para respeitar limite da API)
  const pesquisadorIds = pesquisadoresResp.items.map((p) => p.id);
  const bolsas = await fetchBolsasForIds(pesquisadorIds, signal);

  // Agrupa bolsas por pesquisador
  const bolsasPorPesquisador = new Map();
  for (const bolsa of bolsas) {
    if (bolsa.pesquisador_id) {
      const arr = bolsasPorPesquisador.get(bolsa.pesquisador_id) || [];
      arr.push(bolsa);
      bolsasPorPesquisador.set(bolsa.pesquisador_id, arr);
    }
  }

  // Combina
  const pessoas = pesquisadoresResp.items.map((pesquisador) => {
    const bolsas = bolsasPorPesquisador.get(pesquisador.id) || [];
    const modalidades = [...new Set(bolsas.map((b) => b.modalidade).filter(Boolean))];
    const statuses = [...new Set(bolsas.map((b) => b.status).filter(Boolean))];
    return {
      ...pesquisador,
      bolsas,
      totalBolsas: bolsas.length,
      modalidades,
      statuses,
    };
  });

  return {
    ...pesquisadoresResp,
    items: pessoas,
  };
}

/**
 * Gera a URL da foto do pesquisador - seguindo padrão do SIMCC
 * Tenta endpoint de imagem da API primeiro, cai no DiceBear como fallback
 * 
 * TODO: Quando o backend implementar /pesquisadores/{id}/image,
 * trocar para tentar esse endpoint primeiro.
 */
export function getResearcherImageUrl(researcherId, customBaseUrl) {
  const base = (customBaseUrl || API_BASE).replace(/\/+$/, '');
  // TODO: Descomentar quando endpoint /pesquisadores/{id}/image existir:
  // return `${base}/pesquisadores/${researcherId}/image`;
  
  // Fallback: DiceBear avataaars (mesmo estilo do SIMCC para pesquisadores)
  const avatarSeed = researcherId;
  return `https://api.dicebear.com/7.x/avataaars/svg?seed=${encodeURIComponent(avatarSeed)}&backgroundColor=transparent`;
}

/**
 * Busca a foto do pesquisador via endpoint da API
 * Retorna a URL da foto se existir, null caso contrário
 */
export async function fetchResearcherImage(researcherId, signal) {
  try {
    const resp = await fetch(`${API_BASE}/pesquisadores/${researcherId}/image`, {
      signal,
      redirect: 'manual' // Não seguir redirect automaticamente
    });
    if (resp.ok) {
      // Se houver redirect (307), a URL da foto está no header Location
      if (resp.redirected) {
        return resp.url;
      }
      // Se retornar 200 com JSON
      const data = await resp.json();
      return data.url || null;
    }
    if (resp.status === 404) {
      return null;
    }
    throw new Error(`Erro ao buscar foto: ${resp.status}`);
  } catch (e) {
    console.warn('Erro ao buscar foto do pesquisador:', e);
    return null;
  }
}

/** Busca uma pessoa específica com suas bolsas (para perfil) */
export async function getPersonProfile(
  id,
  signal
) {
  const [pesquisadorResp, bolsasResp] = await Promise.all([
    requestJson(`${API_BASE}/pesquisadores/${id}`, signal),
    requestJson(`${API_BASE}/bolsas/?pesquisador_id=${id}&size=100`, signal).catch(() => ({ items: [] })),
  ]);

  if (!pesquisadorResp) return null;

  const bolsas = bolsasResp.items || [];
  return {
    ...pesquisadorResp,
    bolsas,
    totalBolsas: bolsas.length,
    modalidades: [...new Set(bolsas.map((b) => b.modalidade).filter(Boolean))],
    statuses: [...new Set(bolsas.map((b) => b.status).filter(Boolean))],
  };
}