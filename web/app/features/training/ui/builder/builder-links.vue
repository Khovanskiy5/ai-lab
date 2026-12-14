<script setup lang="ts">
import { computed, ref, watch } from "vue";

import type { Result } from "../../model/builder";
import { edge, type Metric, metrics, series, thickness } from "../../model/builder-links";
import { fmt, signed } from "../../model/numbers";

const { result, ...status } = defineProps<{
    /** Последний снимок учебной модели. */
    result: Result;
    /** Загрузка или другая операция блокирует выбор параметра. */
    disabled: boolean;
}>();
const emit = defineEmits<{ request: [options: Record<string, unknown>] }>();
const headings = ["№", "Точка", "До", "Градиент", "Сейчас", "Δ за шаг", "Δ к точке"];
const size = 8;
const start = ref(0);
const mode = ref<Metric>("current");
const row = computed(() => result.timeline.weights);
const tensor = computed(() => result.tensors.find((item) => item.name === row.value.name));
const rows = computed(() => {
    const shape = tensor.value?.shape ?? [];
    return shape.length > 1 ? (shape[0] ?? 1) : 1;
});
const linear = computed(
    () => rows.value > 1 && !["words.weight", "positions.weight"].includes(row.value.name),
);
const values = computed(() => series(row.value, mode.value));
const updates = computed(() => series(row.value, "update"));
const comparison = computed(() => series(row.value, "comparison"));
const peak = computed(() => Math.max(0, ...values.value.map(Math.abs)));
const slice = computed(() => values.value.slice(start.value, start.value + size));
function cells(index: number): string[] {
    const weights = row.value;
    return [
        String(index),
        fmt(weights.reference[index]),
        fmt(weights.before?.[index]),
        fmt(weights.gradient?.[index]),
        fmt(weights.after[index]),
        fmt(updates.value[index]),
        fmt(comparison.value[index]),
    ];
}
function pick(event: Event): void {
    if (event.target instanceof HTMLSelectElement) {
        emit("request", { operation: "weights", name: event.target.value, row: 0 });
    }
}
function change(event: Event): void {
    if (event.target instanceof HTMLSelectElement) {
        emit("request", {
            operation: "weights",
            name: row.value.name,
            row: Number(event.target.value),
        });
    }
}
function back(): void {
    start.value -= size;
}
function next(): void {
    start.value += size;
}
function title(index: number, value: number): string {
    return `${metrics[mode.value]} [${String(start.value + index)}]: ${signed(value)}`;
}
watch([() => row.value.name, () => row.value.after.length], () => {
    start.value = 0;
});
watch(
    () => result.phase,
    (phase) => {
        if (phase === "backward") {
            mode.value = "gradient";
        } else {
            mode.value = phase === "updated" ? "update" : "current";
        }
    },
);
</script>
<template>
    <div class="row">
        <label
            >Тензор
            <select :disabled="status.disabled" @change="pick">
                <option
                    v-for="item in result.tensors"
                    :key="item.name"
                    :value="item.name"
                    :selected="item.name === row.name"
                >
                    {{ `${item.name} · ${item.shape.join("×")}` }}
                </option>
            </select>
        </label>
        <label v-if="rows > 1"
            >Строка
            <select :disabled="status.disabled" @change="change">
                <option v-for="i in rows" :key="i" :value="i - 1" :selected="i - 1 === row.row">
                    {{ i - 1 }}
                </option>
            </select>
        </label>
    </div>
    <div class="row options">
        <button
            v-for="(name, key) in metrics"
            :key="key"
            type="button"
            :aria-pressed="mode === key"
            :disabled="!series(row, key).length"
            @click="() => (mode = key)"
        >
            {{ name }}
        </button>
    </div>
    <p v-if="linear">
        Каждая линия — один вес между входной координатой и выходом {{ row.row }}. Толщина
        показывает модуль выбранного числа, пунктир — минус. Шкала до ±{{ fmt(peak) }} по всей
        строке.
    </p>
    <p v-else>Это координаты вектора со знаком, а не связи между нейронами.</p>
    <div class="connections">
        <div>
            <div
                v-for="(value, i) in slice"
                :key="start + i"
                class="coordinate"
                :title="title(i, value)"
            >
                <b>{{ start + i }}</b> {{ signed(value) }}
            </div>
        </div>
        <div v-if="linear" class="links">
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
                <path
                    v-for="(value, i) in slice"
                    :key="i"
                    :d="edge(i, slice.length)"
                    :stroke-width="thickness(value, peak)"
                    :class="{ negative: value < 0 }"
                    vector-effect="non-scaling-stroke"
                >
                    <title>{{ title(i, value) }}</title>
                </path>
            </svg>
        </div>
        <b v-if="linear" class="output">Выход {{ row.row }}</b>
    </div>
    <div class="row between">
        <button type="button" :disabled="!start" @click="back">← Назад</button>
        <small>{{ start + 1 }}–{{ start + slice.length }} из {{ values.length }}</small>
        <button type="button" :disabled="start + size >= values.length" @click="next">
            Далее →
        </button>
    </div>
    <details>
        <summary>Все координаты в числах</summary>
        <div class="table-scroll">
            <table>
                <thead>
                    <tr>
                        <th v-for="heading in headings" :key="heading">{{ heading }}</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(_, i) in row.after" :key="i">
                        <td v-for="(cell, j) in cells(i)" :key="j">{{ cell }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </details>
</template>
<style scoped src="../../styles/inspection.css"></style>
<style scoped>
.connections {
    display: grid;
    grid-template-columns: minmax(7rem, 1fr) minmax(1rem, 2fr) minmax(4rem, 1fr);
    margin-block: 0.75rem;
}
.coordinate,
.output {
    padding: 0.25rem;
    border: 1px solid var(--color-edge);
    border-radius: 0.375rem;
    font-size: 0.8125rem;
}
.coordinate {
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 2rem;
}
.output {
    align-self: center;
    text-align: center;
    background: var(--color-wash);
}
.links {
    position: relative;
}
.links svg {
    position: absolute;
    width: 100%;
    height: 100%;
}
path {
    fill: none;
    stroke: var(--color-action);
}
path.negative {
    stroke-dasharray: 6 4;
}
path:hover {
    stroke: var(--color-ink);
}
@media (prefers-reduced-motion: no-preference) {
    path {
        transition: stroke-width 350ms ease;
    }
}
</style>
