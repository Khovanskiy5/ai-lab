<script setup lang="ts">
import { computed, ref, watch } from "vue";

import CurveValues from "./curve-values.vue";

const {
    values,
    axis,
    offsets = [],
    metric = "Ошибка",
    bounds = null,
} = defineProps<{
    /** Ошибки модели в порядке обхода оси. */
    values: number[];
    /** Подпись горизонтальной оси. */
    axis: string;
    /** Смещения от текущих весов вместо номеров шагов. */
    offsets?: number[];
    /** Величина по вертикали. */
    metric?: string;
    /** Общая шкала для двух выборок. */
    bounds?: { low: number; high: number } | null;
}>();
const SCALE = 100;
const PRECISION = 5;
const MINIMUM = 0.001;
const selected = ref<number>();
const last = computed(() => values.length - 1);
const active = computed(() => Math.min(selected.value ?? last.value, last.value));
const low = computed(() => bounds?.low ?? Math.min(...values));
const high = computed(() => bounds?.high ?? Math.max(...values));
const span = computed(() => high.value - low.value || MINIMUM);
const bottom = computed(() => high.value - span.value);
const format = (n: number): string =>
    Number(n.toPrecision(PRECISION)).toLocaleString("ru-RU", {
        maximumSignificantDigits: PRECISION,
    });
const label = (i: number): string => format(offsets[i] ?? i);
const x = (i: number): number => (SCALE * i) / Math.max(1, last.value);
const y = (v: number): number => (SCALE * (high.value - v)) / span.value;

const points = computed(() => values.map((entry, i) => [x(i), y(entry)].join(",")).join(" "));
const rows = computed(() => values.map((entry, i) => ({ label: label(i), value: format(entry) })));
const value = computed(() => values[active.value] ?? 0);
function clear(): void {
    selected.value = undefined;
}
function point(event: PointerEvent): void {
    if (!(event.currentTarget instanceof HTMLElement)) {
        return;
    }
    const box = event.currentTarget.getBoundingClientRect();
    selected.value = Math.max(
        0,
        Math.min(last.value, Math.round(((event.clientX - box.left) / box.width) * last.value)),
    );
}
function move(event: KeyboardEvent): void {
    const keys: Record<string, number> = {
        ArrowLeft: active.value - 1,
        ArrowDown: active.value - 1,
        ArrowRight: active.value + 1,
        ArrowUp: active.value + 1,
        Home: 0,
        End: last.value,
    };
    const index = keys[event.key];
    if (index === undefined) {
        return;
    }
    event.preventDefault();
    selected.value = Math.min(last.value, Math.max(0, index));
}
watch(() => values, clear);
</script>

<template>
    <div class="curve">
        <div v-if="last > 0" class="plot">
            <div class="scale">
                <span>{{ format(high) }}</span>
                <span>{{ format((high + bottom) / 2) }}</span>
                <span>{{ format(bottom) }}</span>
            </div>
            <div class="graph">
                <div
                    class="area"
                    tabindex="0"
                    role="slider"
                    :aria-label="`${metric}. ${axis}`"
                    :aria-valuemin="0"
                    :aria-valuemax="last"
                    :aria-valuenow="active"
                    :aria-valuetext="`${axis}: ${label(active)}, ${metric}: ${format(value)}`"
                    @pointermove="point"
                    @pointerdown="point"
                    @pointerleave="clear"
                    @keydown="move"
                    @blur="clear"
                >
                    <svg viewBox="0 0 100 100" preserveAspectRatio="none">
                        <path d="M0 0H100 M0 50H100 M0 100H100" stroke="var(--color-edge)" />
                        <polyline :points="points" stroke="var(--color-bar)" stroke-width="2" />
                    </svg>
                    <svg class="guide">
                        <line
                            :x1="`${x(active)}%`"
                            :x2="`${x(active)}%`"
                            y2="100%"
                            stroke="var(--color-muted)"
                        />
                        <circle
                            :cx="`${x(active)}%`"
                            :cy="`${y(value)}%`"
                            r="5"
                            fill="var(--color-bar)"
                            stroke="var(--color-paper)"
                            stroke-width="2"
                        />
                    </svg>
                </div>
                <div class="scale labels">
                    <span>{{ label(0) }}</span>
                    <span v-if="last % 2 === 0">{{ label(last / 2) }}</span>
                    <span>{{ label(last) }}</span>
                </div>
            </div>
        </div>
        <div class="row between">
            <span class="readout" role="tooltip">
                {{ axis }}: {{ label(active) }} · {{ metric }}: <strong>{{ format(value) }}</strong>
            </span>
            <small v-if="last === 0">Для кривой нужен первый шаг.</small>
        </div>
        <CurveValues v-if="last > 0" :axis="axis" :metric="metric" :rows="rows" />
    </div>
</template>

<style scoped>
.curve {
    margin-top: 12px;
    min-width: 0;
}
.plot {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 12px;
    padding: 8px 10px 6px 0;
}
.scale {
    display: flex;
    justify-content: space-between;
    color: var(--color-muted);
    font-size: 12px;
}
.plot > .scale {
    height: 150px;
    margin: -9px 0;
    flex-direction: column;
    align-items: flex-end;
}
.labels {
    margin-top: 6px;
}
.area {
    height: 132px;
    position: relative;
    cursor: crosshair;
    touch-action: pan-y;
}
svg {
    width: 100%;
    height: 100%;
    overflow: visible;
    display: block;
}
path,
polyline {
    fill: none;
    vector-effect: non-scaling-stroke;
}
.guide {
    position: absolute;
    inset: 0;
    pointer-events: none;
}
.readout {
    font-size: 14px;
    padding: 5px 8px;
    background: var(--color-wash);
    border-radius: 6px;
}
@media (forced-colors: active) {
    polyline,
    .guide line {
        stroke: CanvasText;
    }
    .guide circle {
        fill: CanvasText;
    }
}
</style>
