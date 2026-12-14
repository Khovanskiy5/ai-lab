<script setup lang="ts">
import { computed, ref } from "vue";

import { type Block, type Config, kinds } from "../../model/builder";
import { MAX_BLOCKS, plan, preset, reorder } from "../../model/builder-graph";

const draft = defineModel<Config>({ required: true });
const selection = ref(0);
const dragging = ref<number>();
const nodes = computed(() => plan(draft.value));
const last = computed(() => nodes.value.length - 1);
const index = computed(() => Math.min(selection.value, last.value));
const current = computed(() => draft.value.blocks?.[index.value]);
const widths = computed(() => [draft.value.width, ...nodes.value.map((node) => node.width)]);
const ROW = 56;
const LANE = 5;

function path(source: number, target: number): string {
    const start = ROW * source + ROW / 2;
    const end = ROW * target + ROW / 2;
    const offset = LANE * target;
    return ["M0", start, "H", offset, "V", end, "H0 l5 -4 M0", end, "l5 4"].join(" ");
}
function toggle(): void {
    draft.value.blocks = draft.value.blocks ? null : preset(draft.value);
    selection.value = 0;
}
function append(): void {
    draft.value.blocks?.push({ kind: "mlp", width: draft.value.width, skip: null });
    selection.value = last.value;
}
function move(target: number | null): void {
    draft.value.blocks = reorder(nodes.value, index.value, target);
    selection.value = target ?? index.value;
}
function up(): void {
    move(index.value - 1);
}
function down(): void {
    move(index.value + 1);
}
function remove(): void {
    move(null);
}
function drag(event: DragEvent, position: number): void {
    dragging.value = position;
    event.dataTransfer?.setData("text/plain", String(position));
}
function drop(position: number): void {
    if (dragging.value !== undefined) {
        selection.value = dragging.value;
        move(position);
    }
    release();
}
function release(): void {
    dragging.value = undefined;
}
function title(node: Block): string {
    return node.kind === "activation" ? draft.value.activation : kinds[node.kind];
}
</script>

<template>
    <h3>Граф архитектуры</h3>
    <button type="button" @click="toggle">
        {{ draft.blocks ? "Вернуть типовые блоки" : "Редактировать схему" }}
    </button>
    <template v-if="current">
        <p>Поток идёт сверху вниз. Перетащите блок или выберите его и нажмите «Выше» или «Ниже».</p>
        <div class="graph">
            <span>0 · Слово + позиция · {{ draft.width }}</span>
            <button
                v-for="(node, i) in nodes"
                :key="i"
                type="button"
                draggable="true"
                :aria-pressed="index === i"
                @click="() => (selection = i)"
                @dragstart="(event) => drag(event, i)"
                @dragover.prevent
                @drop.prevent="() => drop(i)"
                @dragend="release"
            >
                {{ i + 1 }} · {{ title(node) }} · {{ widths[i] }} → {{ node.width }}
                <b v-if="node.skip !== null"> Сумма с №{{ node.skip }}</b>
            </button>
            <span>Норма → словарь · вход {{ draft.width }}</span>
            <svg aria-hidden="true" width="44" :height="ROW * (nodes.length + 1)">
                <g v-for="(node, i) in nodes" :key="i">
                    <path v-if="node.skip !== null" :d="path(node.skip, i + 1)" />
                </g>
            </svg>
        </div>
        <div class="row">
            <button type="button" :disabled="!index" @click="up">Выше</button>
            <button type="button" :disabled="index === last" @click="down">Ниже</button>
            <button type="button" :disabled="!last" @click="remove">Удалить</button>
        </div>
        <label
            >Блок №{{ index + 1 }}
            <select v-model="current.kind">
                <option v-for="(label, kind) in kinds" :key="kind" :value="kind">
                    {{ label }}
                </option>
            </select>
        </label>
        <label v-if="current.kind === 'linear'"
            >Ширина выхода
            <input v-model.number="current.width" type="number" required min="8" max="64" />
        </label>
        <label
            >Прибавить к выходу
            <select v-model="current.skip">
                <option :value="null">Без связи</option>
                <option v-for="n in index + 1" :key="n" :value="n - 1">
                    {{ `№${n - 1} · ${n === 1 ? "Вход" : "Выход"} · ${widths[n - 1]}` }}
                </option>
                <option
                    v-if="current.skip !== null && current.skip > index"
                    :value="current.skip"
                    disabled
                >
                    {{ `№${current.skip} · обратное ребро` }}
                </option>
            </select>
        </label>
        <p>Внимание и MLP включают нормализацию входа. Для суммы нужны одинаковые ширины.</p>
        <button type="button" :disabled="nodes.length >= MAX_BLOCKS" @click="append">
            Добавить блок
        </button>
    </template>
</template>

<style scoped>
.graph {
    position: relative;
    display: grid;
    grid-auto-rows: 56px;
    align-items: center;
    padding-right: 44px;
    text-align: center;
    font-size: 13px;
}
.graph button {
    position: relative;
    font-size: inherit;
    padding: 3px;
    cursor: grab;
}
.graph button[aria-pressed="true"] {
    outline: 2px solid var(--color-bar);
    background: var(--color-wash);
    color: var(--color-ink);
}
.graph button::before,
.graph button:last-of-type::after {
    position: absolute;
    left: 50%;
    content: "↓";
    bottom: 100%;
    color: var(--color-muted);
}
.graph button:last-of-type::after {
    top: 100%;
    bottom: auto;
}
svg {
    position: absolute;
    right: 0;
    top: 0;
    fill: none;
    stroke: var(--color-bar);
    stroke-width: 2;
}
label {
    display: grid;
    gap: 4px;
    margin-top: 10px;
}
select,
input {
    min-height: 36px;
    min-width: 0;
    color: var(--color-ink);
    background-color: var(--color-paper);
}
</style>
