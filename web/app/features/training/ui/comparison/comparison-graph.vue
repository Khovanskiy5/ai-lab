<script setup lang="ts">
import { computed } from "vue";

import type { Metric, Row } from "../../model/comparison";
import { loss as fmt } from "../../model/numbers";
import { horizontal, interact, points, STEPS, vertical } from "../../model/plot";

const step = defineModel<number>("step", { required: true });
const hover = defineModel<number | undefined>("hover", { required: true });
const { rows, metric } = defineProps<{
    /** Варианты для графика и отметки остановки. */
    rows: Row[];
    /** Вид ошибки по вертикальной оси. */
    metric: Metric;
}>();
const index = computed(() => hover.value ?? step.value);
const graph = computed(() => rows.filter((row) => row.key !== "early"));
const early = computed(() => rows.find((row) => row.key === "early"));
const ceiling = computed(() =>
    Math.max(
        1,
        Math.ceil(Math.max(...graph.value.flatMap((r) => r.history.map((h) => h[metric])))),
    ),
);

const scale = computed(() => ({
    left: 46,
    bottom: 264,
    height: 230,
    steps: STEPS,
    ceiling: ceiling.value,
}));
function x(position: number): number {
    return horizontal(scale.value, position);
}
function y(value: number): number {
    return vertical(scale.value, value);
}
const paths = computed(() =>
    graph.value.map((row) => ({
        key: row.key,
        points: points(
            scale.value,
            row.history.map((point) => point[metric]),
        ),
    })),
);
const { preview, clear, choose } = interact(scale, step, hover);
</script>

<template>
    <svg
        viewBox="0 0 700 300"
        role="img"
        aria-label="Ошибка моделей по шагам. Ниже — ползунок и таблица."
        @pointermove="preview"
        @pointerleave="clear"
        @pointercancel="clear"
        @pointerup.left="choose"
    >
        <g v-for="n in [0, 1, 2, 3, 4]" :key="n">
            <line
                x1="46"
                x2="666"
                :y1="y((ceiling * n) / 4)"
                :y2="y((ceiling * n) / 4)"
                stroke="var(--color-edge)"
            />
            <text x="39" :y="y((ceiling * n) / 4) + 5" text-anchor="end">
                {{ fmt((ceiling * n) / 4) }}
            </text>
        </g>
        <text v-for="n in [0, 10, 20, 30, 40, 50]" :key="n" :x="x(n)" y="289" text-anchor="middle">
            {{ n }}
        </text>
        <line :x1="x(index)" :x2="x(index)" y1="29" y2="264" stroke="var(--color-muted)" />
        <polyline
            v-for="line in paths"
            :key="line.key"
            :class="line.key"
            :points="line.points"
            fill="none"
            stroke="currentColor"
            stroke-width="2.6"
        />
        <circle
            v-for="row in graph"
            :key="row.key"
            :class="row.key"
            :cx="x(index)"
            :cy="y(row.history[index]?.[metric] ?? 0)"
            r="5"
            fill="currentColor"
            stroke="var(--color-paper)"
            stroke-width="1.8"
        />
        <g v-if="early">
            <line
                :x1="x(early.selected)"
                :x2="x(early.selected)"
                y1="29"
                y2="264"
                stroke="var(--color-muted)"
                stroke-dasharray="3 4"
            />
            <text :x="Math.max(108, Math.min(588, x(early.selected)))" y="20" text-anchor="middle">
                Возврат · {{ early.selected }}
            </text>
            <path
                :transform="`translate(${x(early.selected)} ${y(early.final[metric])})`"
                d="M0 -8L8 0L0 8L-8 0Z"
                fill="var(--color-paper)"
                stroke="var(--color-ink)"
                stroke-width="2"
            />
        </g>
    </svg>
</template>

<style scoped src="../../styles/variants.css"></style>
<style scoped>
.base {
    color: var(--color-bar);
}

svg[role="img"] {
    width: 100%;
    display: block;
    cursor: crosshair;
    touch-action: pan-y;
}
text {
    font: 16px system-ui;
    fill: var(--color-ink);
}
circle[class] {
    stroke-dasharray: none;
}
@media (max-width: 850px) {
    text {
        font-size: 20px;
    }
}
@media (forced-colors: active) {
    polyline,
    line,
    path {
        stroke: CanvasText;
    }
    circle,
    text {
        fill: CanvasText;
    }
}
</style>
