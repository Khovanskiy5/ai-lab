<script setup lang="ts">
import { computed, watch } from "vue";

import { percent } from "../../../../contracts/trace";
import { curve, type Focus, type Link, links, width } from "../../model/attention";

const focus = defineModel<Focus | undefined>();
const { tokens, rows, masked, layer, isRecording } = defineProps<{
    /** Входные токены с сохранением повторов. */
    tokens: string[];
    /** Строки внимания голов для последней позиции. */
    rows: number[][];
    /** Номер отключённой головы, начиная с единицы. */
    masked: number;
    /** Номер открытого слоя. */
    layer: number;
    /** В записи нет полных матриц проекций. */
    isRecording?: boolean;
}>();
const emit = defineEmits<{ inspect: [head: number] }>();
const edges = computed(() => links(rows, { masked, focus: focus.value }));
const active = computed(() => (focus.value?.side === "head" ? focus.value.index + 1 : 0));
const position = computed(() => (focus.value?.side === "token" ? focus.value.index : -1));
const scores = computed(() => new Map(edges.value.map((edge) => [edge.head, edge.weight])));
const source = computed(() => rows[active.value - 1]);

function reset(): void {
    focus.value = undefined;
}
function select(side: Focus["side"], index: number): void {
    const current = focus.value;
    focus.value = current?.side === side && current.index === index ? undefined : { side, index };
}
function inspect(): void {
    emit("inspect", active.value);
}
function label(index: number): string {
    return `${String(index + 1)} · ${tokens[index] ?? ""}`;
}
function describe(edge: Link): string {
    return `${label(edge.position)} → голова ${String(edge.head + 1)}: ${percent(edge.weight)}`;
}
function score(index: number): string {
    if (masked === index + 1) {
        return "отключена";
    }
    if (active.value) {
        return active.value === index + 1 ? "выбрана" : "";
    }
    const weight = scores.value.get(index);
    return weight === undefined ? "" : percent(weight);
}
watch(() => tokens, reset);
watch(
    () => masked,
    () => {
        if (masked && active.value === masked) {
            reset();
        }
    },
);
</script>

<template>
    <div class="row between">
        <h2>Граф связей · слой {{ layer }}</h2>
        <button type="button" :disabled="!focus" @click="reset">Общий вид</button>
    </div>
    <p>
        Слева — входные токены. Справа — головы внимания последней позиции
        <code>{{ label(tokens.length - 1) }}</code
        >. Чем толще линия, тем больше вес внимания. Это не мера влияния на ответ.
    </p>
    <p v-if="!focus">
        У каждой головы показана самая сильная связь. Нажмите на токен или голову, чтобы увидеть все
        связи выбранного узла.
    </p>
    <div v-else-if="active" class="row between">
        <b>Голова {{ active }} · как распределены её 100 % внимания</b>
        <button v-if="!isRecording" type="button" @click="inspect">
            Открыть QKV головы {{ active }}
        </button>
    </div>
    <p v-else>
        Сколько внимания каждая голова уделяет позиции <code>{{ label(position) }}</code
        >. У каждой головы свои 100 %.
    </p>
    <div class="columns" aria-hidden="true"><b>Токены</b><b>Головы</b></div>
    <div class="network">
        <div class="nodes">
            <button
                v-for="(_, i) in tokens"
                :key="i"
                type="button"
                :title="label(i)"
                :aria-pressed="position === i"
                @click="() => select('token', i)"
            >
                <span>{{ label(i) }}</span>
                <strong v-if="source">{{ percent(source[i] ?? 0) }}</strong>
            </button>
        </div>
        <div class="links">
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
                <path
                    v-for="edge in edges"
                    :key="`${edge.head}:${edge.position}`"
                    :d="curve(edge, tokens.length, rows.length)"
                    :stroke-width="width(edge.weight)"
                    vector-effect="non-scaling-stroke"
                >
                    <title>{{ describe(edge) }}</title>
                </path>
            </svg>
        </div>
        <div class="nodes">
            <button
                v-for="(_, i) in rows"
                :key="i"
                type="button"
                :aria-pressed="active === i + 1"
                :disabled="masked === i + 1"
                @click="() => select('head', i)"
            >
                <span>Голова {{ i + 1 }}</span>
                <strong>{{ score(i) }}</strong>
            </button>
        </div>
    </div>
    <details>
        <summary>Связи в числах ({{ edges.length }})</summary>
        <table>
            <thead>
                <tr>
                    <th>Источник</th>
                    <th>Голова</th>
                    <th>Вес</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="edge in edges" :key="`${edge.head}:${edge.position}`">
                    <td>{{ label(edge.position) }}</td>
                    <td>{{ edge.head + 1 }}</td>
                    <td>{{ percent(edge.weight) }}</td>
                </tr>
            </tbody>
        </table>
    </details>
</template>

<style scoped>
.columns,
.network {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(22%, 2fr) minmax(0, 1fr);
}
.columns {
    margin-block: 0.75rem 0.25rem;
    text-align: center;
}
.columns b:last-child {
    grid-column: 3;
}
.nodes {
    display: flex;
    flex-direction: column;
    justify-content: space-around;
}
.nodes button {
    display: flex;
    flex-wrap: wrap;
    align-content: center;
    justify-content: space-evenly;
    column-gap: 0.25rem;
    block-size: 3rem;
    margin-block: 0.125rem;
    padding: 0.125rem;
}
.nodes span {
    max-inline-size: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.links {
    position: relative;
}
.links svg {
    position: absolute;
    inline-size: 100%;
    block-size: 100%;
}
.links path {
    fill: none;
    stroke: var(--color-action);
    opacity: 0.65;
}
.links path:hover {
    opacity: 1;
    stroke: var(--color-ink);
}
th,
td {
    padding: 0.25rem 0.5rem;
    text-align: start;
}
@media (width <= 42rem) {
    .columns,
    .network {
        grid-template-columns: 35% 30% 35%;
    }
}
</style>
