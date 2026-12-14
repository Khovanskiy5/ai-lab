<script setup lang="ts">
import { computed, type DirectiveBinding } from "vue";

import type { Selection } from "../../model/equations";
import { session } from "../../model/session";
import EquationPanel from "./equation-panel.vue";

const coord = defineModel<number>("coord", { required: true });
const {
    values,
    label,
    table: isTable,
    delta,
    selection = null,
} = defineProps<{
    /** Вектор выбранной операции. */
    values: number[];
    /** Название операции. */
    label: string;
    /** Показывать числа вместо карты. */
    table: boolean;
    /** Разность с предыдущим состоянием выбранной координаты. */
    delta: number | null;
    /** В графе отдельная карточка нейрона передаёт только вектор. */
    selection?: Selection | null;
}>();
const { snapshot, frame } = session();
const actual = computed(() => values[coord.value]);
const source = computed<Selection | undefined>(() => {
    if (selection) {
        return selection;
    }
    const current = snapshot.value;
    if (frame.value && current?.neurons === values) {
        return {
            snapshot: current,
            frame: frame.value,
            position: 0,
            stage: "neurons",
            isMasked: false,
        };
    }
    return undefined;
});
const peak = computed(() => Math.max(...values.map(Math.abs)));
const stats = computed(() => {
    const a = values;
    const avg = a.reduce((s, n) => s + n, 0) / a.length;
    return {
        avg,
        min: Math.min(...a),
        max: Math.max(...a),
        sd: Math.sqrt(a.reduce((s, n) => s + (n - avg) ** 2, 0) / a.length),
    };
});
const size = 128;
const start = computed(() => Math.floor(coord.value / size) * size);
const slice = computed(() => values.slice(start.value, start.value + size));
function n(value: number | undefined): string {
    return value?.toLocaleString("ru-RU", { maximumSignificantDigits: 6 }) ?? "—";
}
function pick(value: number): void {
    coord.value = Math.min(values.length - 1, Math.max(0, Math.trunc(value) || 0));
}
const scale = 100;
function vHeat(element: HTMLElement, binding: DirectiveBinding<number>): void {
    const value = binding.value;
    const color = value < 0 ? "var(--negative)" : "var(--color-bar)";
    const ratio = peak.value ? (scale * Math.abs(value)) / peak.value : 0;
    element.style.background = `color-mix(in srgb, ${color} ${String(ratio)}%, var(--color-edge))`;
}
function input(event: Event): void {
    if (event.target instanceof HTMLInputElement) {
        pick(Number(event.target.value));
    }
}
function backward(): void {
    pick(start.value - size);
}
function forward(): void {
    pick(start.value + size);
}
</script>
<template>
    <div class="readout">
        <b>{{ label }} · длина вектора: {{ values.length }}</b>
        <p>
            Минимум {{ n(stats.min) }} · максимум {{ n(stats.max) }} · среднее {{ n(stats.avg) }} ·
            стандартное отклонение {{ n(stats.sd) }}
        </p>
        <div class="row">
            <label
                >Координата
                <input
                    type="number"
                    min="0"
                    :max="values.length - 1"
                    :value="coord"
                    @input="input" /></label
            ><b>[{{ coord }}] = {{ n(values[coord]) }}</b
            ><span v-if="delta !== null">Изменение: {{ n(delta) }}</span>
        </div>
        <div v-if="isTable" class="numbers">
            <button
                v-for="(value, i) in slice"
                :key="i"
                type="button"
                :aria-pressed="coord === start + i"
                @click="() => pick(start + i)"
            >
                {{ start + i }}: {{ n(value) }}
            </button>
        </div>
        <div v-else class="heat">
            <button
                v-for="(value, i) in slice"
                :key="i"
                v-heat="value"
                type="button"
                :aria-pressed="coord === start + i"
                :title="`[${start + i}] = ${value}`"
                @click="() => pick(start + i)"
                @focus="() => pick(start + i)"
            >
                <span class="coordinate">Координата {{ start + i }}: {{ n(value) }}</span>
            </button>
        </div>
        <div class="row between">
            <button type="button" :disabled="start === 0" @click="backward">←</button
            ><small
                >Показаны {{ start }}–{{ start + slice.length - 1 }} из {{ values.length }}.
                Оранжевый − · серый 0 · синий +. Шкала до ±{{ n(peak) }}.</small
            ><button type="button" :disabled="start + size >= values.length" @click="forward">
                →
            </button>
        </div>
        <EquationPanel
            v-if="source && actual !== undefined"
            :selection="source"
            :coord="coord"
            :actual="actual"
        />
    </div>
</template>
<style scoped>
.readout {
    --negative: var(--color-dropout);
    background: var(--color-bg);
    padding: 14px;
    border-radius: 12px;
    margin: 12px 0 18px;
}
.heat,
.numbers {
    display: grid;
    grid-template-columns: repeat(16, minmax(0, 1fr));
    gap: 3px;
    margin: 12px 0;
}
.coordinate {
    position: absolute;
    clip-path: inset(50%);
    white-space: nowrap;
    overflow: hidden;
    inline-size: 1px;
    block-size: 1px;
}
.heat button {
    padding: 0;
    height: 21px;
    border-radius: 3px;
    border: 0;
}
.heat button:is(:hover, [aria-pressed="true"]) {
    outline: 2px solid var(--color-ink);
}
.numbers {
    grid-template-columns: repeat(auto-fit, minmax(135px, 1fr));
    max-height: 230px;
    overflow: auto;
}
input {
    width: 90px;
}
@media (max-width: 550px) {
    .heat {
        grid-template-columns: repeat(8, 1fr);
    }
}
@media (forced-colors: active), print {
    .heat button {
        border: 1px solid CanvasText;
    }
}
</style>
