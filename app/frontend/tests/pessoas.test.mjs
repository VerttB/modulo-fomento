import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { fileURLToPath } from "node:url";
import { build } from "vite";

// Compila o serviço real em memória, usando o mesmo compilador do frontend.
const bundle = await build({
  configFile: false,
  logLevel: "silent",
  define: { "import.meta.env.VITE_API_BASE_URL": JSON.stringify("https://api.test/api/v1") },
  build: {
    write: false,
    minify: false,
    lib: { entry: fileURLToPath(new URL("../src/services/pessoas.ts", import.meta.url)), formats: ["es"] },
  },
});
const output = Array.isArray(bundle) ? bundle[0].output : bundle.output;
const code = output.find((item) => item.type === "chunk").code;
const { getPeoplePage, getPersonProfile } = await import(`data:text/javascript;base64,${Buffer.from(code).toString("base64")}`);
const originalFetch = globalThis.fetch;
afterEach(() => { globalThis.fetch = originalFetch; });

const person = (id) => ({ id, nome: `Pessoa ${id}`, imagem: `https://simcc.test/${id}/image` });
const bolsa = (id, pesquisador_id, modalidade = "IC", status = "REGULAR") => ({ id, pesquisador_id, modalidade, status });
const page = (items, total = items.length, current = 1, size = 100) => ({
  items, total, page: current, size, pages: Math.ceil(total / size),
});
function mockApi(handler) {
  const calls = [];
  globalThis.fetch = async (path, options) => {
    options?.signal?.throwIfAborted();
    const url = new URL(path);
    calls.push(url);
    const result = handler(url);
    return result instanceof Response ? result : Response.json(result);
  };
  return calls;
}

test("vincula apenas o histórico correspondente, preserva imagem e usa todas as páginas", async () => {
  const calls = mockApi((url) => {
    if (url.pathname.endsWith("/pesquisadores/")) return page([person("a"), person("b"), person("c")], 3, 1, 12);
    assert.deepEqual(url.searchParams.getAll("pesquisador_id"), ["a", "b", "c"]);
    assert.equal(url.searchParams.get("incluir_conflitos"), "true");
    if (url.searchParams.get("page") === "1") {
      return page(Array.from({ length: 100 }, (_, i) => bolsa(`a-${i}`, "a")), 102);
    }
    return page([bolsa("b-1", "b", "Mestrado", "PENDENTE_REVISAO"), bolsa("b-2", "b")], 102, 2);
  });
  const result = await getPeoplePage(1, 12, "Pessoa");
  assert.equal(calls.length, 3);
  assert.equal(calls[0].searchParams.get("termo"), "Pessoa");
  assert.equal(result.total, 3);
  assert.equal(result.items[0].totalBolsas, 100);
  assert.equal(result.items[0].imagem, "https://simcc.test/a/image");
  assert.equal(result.items[1].totalBolsas, 2);
  assert.deepEqual(result.items[1].modalidades, ["Mestrado", "IC"]);
  assert.deepEqual(result.items[1].statuses, ["PENDENTE_REVISAO", "REGULAR"]);
  assert.deepEqual(result.items[2].bolsas, []);
});

test("não consulta bolsas quando a página de pesquisadores está vazia", async () => {
  const calls = mockApi(() => page([]));
  const result = await getPeoplePage(1, 12);
  assert.deepEqual(result.items, []);
  assert.equal(calls.length, 1);
});

test("respeita o limite de IDs sem repetir consultas por pesquisador duplicado", async () => {
  const researchers = Array.from({ length: 101 }, (_, i) => person(String(i)));
  const calls = mockApi((url) => url.pathname.endsWith("/pesquisadores/")
    ? page([...researchers, researchers[0]]) : page([]));
  await getPeoplePage(1, 100);
  const scholarshipCalls = calls.filter((url) => url.pathname.endsWith("/bolsas/"));
  assert.deepEqual(scholarshipCalls.map((url) => url.searchParams.getAll("pesquisador_id").length), [100, 1]);
});

test("perfil usa o histórico completo e não oculta falhas como ausência de bolsas", async () => {
  mockApi((url) => url.pathname.endsWith("/pesquisadores/a")
    ? person("a") : new Response(JSON.stringify({ detail: "Falha ao consultar histórico" }), { status: 503 }));
  await assert.rejects(getPersonProfile("a"), /Falha ao consultar histórico/);
});

test("perfil preserva resumo e vínculo por pesquisador", async () => {
  mockApi((url) => {
    if (url.pathname.endsWith("/pesquisadores/a")) return person("a");
    assert.deepEqual(url.searchParams.getAll("pesquisador_id"), ["a"]);
    return page([bolsa("1", "a")]);
  });
  const result = await getPersonProfile("a");
  assert.equal(result.totalBolsas, 1);
  assert.deepEqual(result.modalidades, ["IC"]);
});

test("interrompe o histórico quando a consulta da página é cancelada", async () => {
  const controller = new AbortController();
  const calls = mockApi(() => {
    controller.abort();
    return page([person("a")]);
  });
  await assert.rejects(getPeoplePage(1, 12, "", controller.signal), { name: "AbortError" });
  assert.equal(calls.length, 1);
});
