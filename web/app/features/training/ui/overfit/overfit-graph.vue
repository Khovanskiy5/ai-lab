<script setup lang="ts">
import { computed } from "vue";

import { loss } from "../../model/numbers";
import { type Run, series } from "../../model/overfit";
import { entry, horizontal, interact, points, vertical } from "../../model/plot";

const step = defineModel<number>("step", { required: true });
const hover = defineModel<number | undefined>("hover", { required: true });
const { history, best } = defineProps<{
    /** Ошибки и прогнозы по шагам. */
    history: Run["history"];
    /** Шаг с наименьшей ошибкой на проверке. */
    best: number;
}>();
const last = computed(() => history.length - 1);
const index = computed(() => hover.value ?? step.value);
const current = computed(() => entry(history, index.value));
const ceiling = computed(() =>
    Math.ceil(Math.max(...history.flatMap((row) => [row.train, row.validation]))),
);

const scale = computed(() => ({
    left: 38,
    bottom: 215,
    height: 190,
    steps: last.value,
    ceiling: ceiling.value,
}));
const lines = computed(() =>
    series.map(({ key }) => ({
        key,
        points: points(
            scale.value,
            history.map((row) => row[key]),
        ),
    })),
);
function x(position: number): number {
    return horizontal(scale.value, position);
}
function y(value: number): number {
    return vertical(scale.value, value);
}
const { preview, clear, choose } = interact(scale, step, hover);
function start(): void {
    step.value = 0;
}
function minimum(): void {
    step.value = best;
}
function end(): void {
    step.value = last.value;
}
</script>

<template>
    <div>
        <svg
            viewBox="0 0 700 252"
            role="img"
            aria-label="Средняя ошибка по шагам. Ниже — ползунок и таблица."
            @pointermove="preview"
            @pointerleave="clear"
            @pointercancel="clear"
            @pointerup.left="choose"
        >
            <g v-for="i in [0, 1, 2, 3, 4]" :key="i">
                <line
                    x1="38"
                    x2="658"
                    :y1="y((i * ceiling) / 4)"
                    :y2="y((i * ceiling) / 4)"
                    stroke="var(--color-edge)"
                />
                <text x="33" :y="y((i * ceiling) / 4) + 5" text-anchor="end">
                    {{ loss((i * ceiling) / 4) }}
                </text>
            </g>
            <text
                v-for="i in [0, 10, 20, 30, 40, 50]"
                :key="i"
                :x="x(i)"
                y="239"
                text-anchor="middle"
            >
                {{ i }}
            </text>
            <line
                :x1="x(best)"
                :x2="x(best)"
                y1="20"
                y2="215"
                stroke="var(--color-muted)"
                stroke-dasharray="3 4"
            />
            <text :x="Math.min(620, Math.max(80, x(best)))" y="15" text-anchor="middle">
                Мин. {{ best }}
            </text>
            <line :x1="x(index)" :x2="x(index)" y1="23" y2="215" stroke="var(--color-ink)" />
            <g v-for="s in lines" :key="s.key" :class="s.key">
                <polyline
                    :points="s.points"
                    stroke="currentColor"
                    fill="none"
                    stroke-width="2.5"
                    :stroke-dasharray="s.key === 'train' ? 'none' : '8 4'"
                />
                <circle
                    :cx="x(index)"
                    :cy="y(current[s.key])"
                    r="6"
                    fill="currentColor"
                    stroke="var(--color-paper)"
                    stroke-width="2"
                />
            </g>
        </svg>
        <input v-model.number="step" type="range" min="0" :max="last" aria-label="Шаг обучения" />
        <div class="row">
            <button type="button" :aria-pressed="step === 0" @click="start">До обучения</button>
            <button type="button" :aria-pressed="step === best" @click="minimum">
                Минимум · {{ best }}
            </button>
            <button type="button" :aria-pressed="step === last" @click="end">
                Конец · {{ last }}
            </button>
        </div>
    </div>
</template>

<style scoped>
.train {
    color: var(--color-bar);
}
.validation {
    color: var(--color-dropout);
}
svg {
    display: block;
    width: 100%;
    cursor: crosshair;
    touch-action: pan-y;
}
text {
    fill: var(--color-ink);
    font: 15px system-ui;
}
input {
    display: block;
    width: 100%;
    margin: 6px 0 14px;
}
input[type="range"] {
    width: 89%;
    margin: 0 auto 12px;
}
@media (max-width: 820px) {
    text {
        font-size: 20px;
    }
}
@media (forced-colors: active) {
    polyline,
    line {
        stroke: CanvasText;
    }
    circle,
    text {
        fill: CanvasText;
    }
}
</style>
