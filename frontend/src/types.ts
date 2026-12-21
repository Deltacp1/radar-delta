export type CatKey = 'est' | 'bol' | 'ext' | 'mes' | 'pub' | 'des';

export interface Categoria { chave: CatKey; nome: string; aba: string }

export type Modalidade = 'Presencial' | 'Híbrido' | 'Remoto' | 'Híbrido ou presencial' | 'Não informado';

/** Oportunidade como a API Django entrega (radar/services.py). */
export interface ItemApi {
  chave: string;
  categoria: CatKey;
  aba: string;
  linha: number;
  titulo: string;
  organizacao: string;
  tipo: string;
  area: string;
  aderencia: string;
  local: string;
  modalidade: Modalidade;
  remuneracao: string;
  prazo: string | null;
  prazo_texto: string;
  link: string | null;
  por_que: string;
  status: string;
  feito: boolean;
  status_possiveis: string[];
  rotulo_feito: string;
  campos: [string, string][];
  /** Quando a marcação sincronizada (celular, notebook, widget) foi feita, se houver. */
  marcado_em?: string;
}

export interface RespostaApi {
  atualizado_em: string | null;
  categorias: Categoria[];
  status_encerrados: string[];
  itens: ItemApi[];
  /** true quando o servidor guarda as marcações no GitHub para todos os aparelhos. */
  sincronia?: boolean;
}

/** Item já com o estado calculado no navegador (dias restantes e marcações). */
export interface Item extends ItemApi {
  dias: number | null;
  encerrada: boolean;
  marcada: boolean;
}

export interface Marcacao { status: string; feito: boolean; em: string }

export interface Perfil {
  titulo: string;
  resumo: string[];
  links: { rotulo: string; url: string }[];
  competencias: { grupo: string; itens: string[]; destaques: string[] }[];
  trajetoria: [string, string][];
}
