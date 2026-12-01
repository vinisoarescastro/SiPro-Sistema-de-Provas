import { vi } from 'vitest';

/** Resposta HTTP JSON (200 por padrão). */
export function jsonResponse(body: unknown, init: ResponseInit = {}): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
}

/** Resposta de erro HTTP sem corpo. */
export function errorResponse(status: number, statusText: string): Response {
  return new Response(null, { status, statusText });
}

/** Substitui o fetch global por um mock (restaurado automaticamente: unstubGlobals). */
export function mockFetch() {
  const fn = vi.fn<typeof fetch>();
  vi.stubGlobal('fetch', fn);
  return fn;
}

/** Promise que nunca resolve: congela a tela no estado de "carregando". */
export function pendente<T = never>(): Promise<T> {
  return new Promise<T>(() => {});
}
