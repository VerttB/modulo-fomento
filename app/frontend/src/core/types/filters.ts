export interface ScholarshipFilters {
  from: string;
  to: string;
  modality: string[];
  city: string[];
  institution: string[];
  area: string[];
  largeArea: string[];
  territory: string[];
}

export type ScholarshipFilterKey = keyof ScholarshipFilters;

export const emptyScholarshipFilters: ScholarshipFilters = {
  from: "",
  to: "",
  modality: [],
  city: [],
  institution: [],
  area: [],
  largeArea: [],
  territory: [],
};

// Recorte padrão do painel: os dois anos mais recentes (ano atual e anterior).
export function defaultScholarshipFilters(): ScholarshipFilters {
  const currentYear = new Date().getFullYear();
  return {
    ...emptyScholarshipFilters,
    from: String(currentYear - 1),
    to: String(currentYear),
  };
}
