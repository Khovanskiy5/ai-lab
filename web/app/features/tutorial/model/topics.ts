import { type screens } from "../../../contracts/workspace";
import { glossary, type Topic } from "./glossary";
import { lessons } from "./lessons";

type Page = (typeof screens)[number]["slug"];
export const guides: Record<Page, Topic[]> = {
    intro: ["token", "layer", "vector", "score"],
    debug: ["pass", "layer", "tensor", "qkv", "mlp"],
    grid: ["pass", "token", "rank", "branch"],
    learning: ["weight", "loss", "gradient", "rate"],
    parameters: ["weight", "bias", "neuron", "change"],
    geometry: ["vector", "projection", "geometry", "attention"],
    context: ["context", "vector", "geometry", "change"],
    features: ["neuron", "mlp", "gradient", "sae", "test"],
    generation: ["sample", "filters", "beam", "cache"],
    builder: ["trainingstep", "width", "optimizer", "training"],
    network: ["token", "attention", "mlp", "skip"],
    circuits: ["rank", "attention", "change", "delta"],
    facts: ["edit", "entropy", "rank", "test"],
    profiling: ["time", "cpu", "precision", "cache"],
    glossary: [],
};

export function topic(value: string): value is Topic {
    return Object.hasOwn(glossary, value);
}
const topics = Object.keys(glossary)
    .filter(topic)
    .sort((a, b) => glossary[a][0].localeCompare(glossary[b][0], "ru"));
function normalize(text: string): string {
    return text
        .toLowerCase()
        .replaceAll("ё", "е")
        .replaceAll("кеш", "кэш")
        .replaceAll("kv-cache", "kvкэш")
        .replaceAll(/[^\p{L}\p{N}]+/gu, "");
}
function contents(key: Topic): string {
    const [explanation, example, question, answer] = lessons[key];
    return normalize([glossary[key][1], explanation, example, question, answer].join(" "));
}
const descriptions = new Map(topics.map((key) => [key, contents(key)]));
export function search(query: string, preferred: Topic[]): Topic[] {
    const part = normalize(query);
    const source = [...new Set([...preferred, ...topics])];
    if (!part) {
        return source;
    }
    const names = source.filter((key) => normalize(glossary[key][0]).includes(part));
    const more = source.filter((key) => descriptions.get(key)?.includes(part) ?? false);
    return [...new Set([...names, ...more])];
}

const labels: [RegExp, Topic][] = [
    [/сэмплир|выбрать случайно/iu, "sample"],
    [/правк[аиу] ранга|сила, ‰/iu, "edit"],
    [/проверочн|выборк/iu, "test"],
    [/профилирован|медиан/iu, "time"],
    [/ln p/iu, "log"],
    [/обновить веса|шаг обучения/iu, "trainingstep"],
    [/трансформер|qwen/iu, "model"],
    [/qkv|q\s*[,·]|ключи и значения/iu, "qkv"],
    [/rmsnorm|масштаб чисел/iu, "norm"],
    [/rope|поворот позиц/iu, "rope"],
    [/нейрон/iu, "neuron"],
    [/mlp/iu, "mlp"],
    [/голов|внимани/iu, "attention"],
    [/числа и формулы|тензор|матриц/iu, "tensor"],
    [/вектор|эмбеддинг|координат/iu, "vector"],
    [/градиент|обратная трассировка/iu, "gradient"],
    [/автоэнкодер|sae|атлас/iu, "sae"],
    [/seed|зерно/iu, "seed"],
    [/ширина/iu, "width"],
    [/скорость обучения|^скорость$/iu, "rate"],
    [/оптимизатор|adam|sgd/iu, "optimizer"],
    [/(?:^активация)|relu|gelu|silu|tanh/iu, "activation"],
    [/dropout/iu, "dropout"],
    [/температур/iu, "random"],
    [/top[- ]?[kp]|min[- ]?p/iu, "filters"],
    [/штраф/iu, "repeat"],
    [/лучей|лучевой|сравнить цепочки/iu, "beam"],
    [/кэш|кеш|kv-cache/iu, "cache"],
    [/pca|umap/iu, "geometry"],
    [/косинус|направлени/iu, "projection"],
    [/контекст/iu, "context"],
    [/энтропи/iu, "entropy"],
    [/логит|softmax|вероятност/iu, "score"],
    [/fp16|fp32|bf16|int4|int8|квантизаци/iu, "precision"],
    [/cpu|flop|киб|миб/iu, "cpu"],
    [/лидер|разрыв|место/iu, "rank"],
    [/перенос|вмешательство/iu, "change"],
    [/ветк|шкала|шаг записи/iu, "branch"],
    [/проход|точк[аиу] останова|^шаг$|начать с паузы/iu, "pass"],
    [/токен|добавить фрагментов/iu, "token"],
    [/слой|слои|слоя|блоки|этап обработки/iu, "layer"],
    [/смещени/iu, "bias"],
    [/(?:^вес)|параметр/iu, "weight"],
    [/остаточн|проекци/iu, "skip"],
    [/переобучени|обобщени/iu, "training"],
    [/ошибка обучени|точность на/iu, "loss"],
    [/Δ/u, "delta"],
];
export function identify(label: string): Topic | undefined {
    return labels.find(([pattern]) => pattern.test(label.trim()))?.[1];
}
