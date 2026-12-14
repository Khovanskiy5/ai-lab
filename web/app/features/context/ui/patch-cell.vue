<script setup lang="ts">
import { computed } from "vue";

import { percent } from "../../../contracts/trace";
import type { Prediction, Selection } from "../model/context";
import { signed } from "../model/numbers";

const selection = defineModel<Selection>({ required: true });
const { point, cell, delta, limit } = defineProps<{
    /** Слой и позиция переноса. */ point: Selection;
    /** Прогноз после переноса. */ cell: Prediction;
    /** Изменение в процентных пунктах. */ delta: number;
    /** Граница общей шкалы карты. */ limit: number;
}>();
const emit = defineEmits<{ preview: [value: (Selection & { cell: Prediction }) | undefined] }>();
const full = 100;
const shade = computed(() => {
    const amount = limit === 0 ? 0 : (full * Math.abs(delta)) / limit;
    const pole = delta < 0 ? "var(--color-negative)" : "var(--color-positive)";
    return `color-mix(in oklab, ${pole} ${String(amount)}%, var(--color-zero))`;
});
function choose(): void {
    selection.value = point;
}
function show(): void {
    emit("preview", { ...point, cell });
}
function clear(): void {
    emit("preview", undefined);
}
const label = computed(() =>
    [
        `Слой ${String(point.layer)}`,
        `позиция ${String(point.position)}`,
        `изменение ${signed(delta)} п. п.`,
        `вероятность ${percent(cell.probability)}`,
        `место ${String(cell.rank)}`,
        `лидер ${cell.leader}`,
    ].join(", "),
);
</script>

<template>
    <div class="cell">
        <button
            type="button"
            :aria-pressed="selection.layer === point.layer && selection.position === point.position"
            :aria-label="label"
            @pointerenter="show"
            @focus="show"
            @pointerleave="clear"
            @blur="clear"
            @click="choose"
        >
            {{ signed(delta) }}
        </button>
        <svg aria-hidden="true"><rect width="100%" height="100%" :fill="shade" /></svg>
    </div>
</template>

<style scoped>
.cell {
    position: relative;
}
button {
    width: 100%;
    min-width: 68px;
    padding: 18px 3px 3px;
    border-radius: 5px;
    border-color: transparent;
}
button:is(:hover, :focus-visible, [aria-pressed="true"]) {
    outline: 2px solid var(--color-action);
    outline-offset: -2px;
}
svg {
    position: absolute;
    pointer-events: none;
    left: 4px;
    top: 4px;
    width: calc(100% - 8px);
    height: 15px;
    border-radius: 3px;
}
@media (forced-colors: active), print {
    svg {
        display: none;
    }
    button {
        padding-top: 3px;
    }
}
</style>
