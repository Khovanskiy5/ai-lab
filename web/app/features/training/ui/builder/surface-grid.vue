<script setup lang="ts">
import { computed } from "vue";

import type { Surface } from "../../model/builder";
import { CENTER, type Cursor, format, LEVELS, shift } from "../../model/surface";
import SurfaceLegend from "./surface-legend.vue";

const selected = defineModel<number>("row", { required: true });
const cursor = defineModel<Cursor>("cursor", { required: true });
const { surface, offsets, ...status } = defineProps<{
    /** Значения ошибки по строкам. */
    surface: Surface;
    /** Вертикальные смещения сверху вниз. */
    offsets: number[];
    /** Показывать штриховку поверх цвета. */
    texture: boolean;
}>();
const low = computed(() => Math.min(...surface.losses.flat()));
const high = computed(() => Math.max(...surface.losses.flat()));
const readout = computed(() => detail(...cursor.value));
function detail(row: number, col: number): string {
    const loss = format(surface.losses[row]?.[col]);
    return `Ошибка ${loss} · Δx ${shift(surface.offsets[col])} · Δy ${shift(offsets[row])}`;
}
function tone(value: number): string {
    const level = Math.round(((LEVELS - 1) * (value - low.value)) / (high.value - low.value || 1));
    return `tone-${String(level)}`;
}
function choose(row: number, col: number): void {
    selected.value = row;
    cursor.value = [row, col];
}
function move(event: KeyboardEvent, row: number, col: number): void {
    const columns = surface.offsets.length;
    const moves: Record<string, number> = {
        ArrowRight: 1,
        ArrowLeft: -1,
        ArrowDown: columns,
        ArrowUp: -columns,
    };
    const step = moves[event.key];
    if (step === undefined || !(event.currentTarget instanceof HTMLElement)) {
        return;
    }
    event.preventDefault();
    const grid = event.currentTarget.closest(".tiles");
    grid?.querySelectorAll("button")[row * columns + col + step]?.focus();
}
</script>

<template>
    <div class="landscape" :class="{ texture: status.texture }">
        <div class="heat heat-scroll">
            <div class="vertical">
                <span>+{{ format(surface.radius) }}</span
                ><span>Δy 0</span><span>−{{ format(surface.radius) }}</span>
            </div>
            <div
                class="tiles"
                role="group"
                aria-label="Карта ошибки. Стрелки перемещают фокус, ввод выбирает сечение."
            >
                <div
                    v-for="(row, r) in surface.losses"
                    :key="r"
                    class="strip"
                    :class="{ chosen: r === selected }"
                >
                    <button
                        v-for="(v, c) in row"
                        :key="c"
                        type="button"
                        :tabindex="r === cursor[0] && c === cursor[1] ? 0 : -1"
                        :class="[tone(v), { center: r === CENTER && c === CENTER }]"
                        @focus="() => (cursor = [r, c])"
                        @pointerenter="() => (cursor = [r, c])"
                        @keydown="(event) => move(event, r, c)"
                        @click="() => choose(r, c)"
                    >
                        <span class="cell-label">{{ detail(r, c) }}</span>
                    </button>
                </div>
            </div>
            <div class="horizontal">
                <span>−{{ format(surface.radius) }}</span
                ><span>Δx 0</span><span>+{{ format(surface.radius) }}</span>
            </div>
        </div>
        <SurfaceLegend :low="low" :high="high" />
        <div class="tip" role="tooltip">{{ readout }}</div>
    </div>
</template>
<style scoped src="../../styles/surface.css"></style>

<style scoped>
.vertical,
.horizontal {
    display: flex;
    justify-content: space-between;
    font-size: 13px;
    color: var(--color-muted);
}
.vertical {
    flex-direction: column;
    text-align: right;
}
.horizontal {
    grid-column: 2;
}
.tip {
    padding: 6px 8px;
    border-radius: 6px;
    font-size: 14px;
    background: var(--color-wash);
    margin-bottom: 8px;
}
.strip {
    display: grid;
    grid-template-columns: repeat(9, 1fr);
}
.chosen {
    outline: 1px solid var(--color-ink);
    outline-offset: 1px;
}
.strip button {
    position: relative;
    border: 1px solid var(--color-paper);
    border-radius: 0;
    aspect-ratio: 1;
    background: var(--color-tone, transparent);
    min-inline-size: 1.5rem;
    padding: 0;
}
.strip button:hover,
.strip button:focus-visible {
    z-index: 1;
    outline: 2px solid var(--color-ink);
    outline-offset: 0;
}
.center::after {
    content: "";
    position: absolute;
    inset: 30%;
    border-radius: 50%;
    background: var(--color-ink);
    box-shadow: 0 0 0 2px var(--color-paper);
}
.strip button::before {
    position: absolute;
    inset: 0;
    background: repeating-linear-gradient(
        45deg,
        var(--color-ink) 0 1px,
        transparent 1px var(--size-stripe, 0.5rem)
    );
    opacity: 0.5;
}
.texture .strip button::before {
    content: "";
}
@media print, (forced-colors: active) {
    .strip button::before {
        content: "";
        forced-color-adjust: none;
    }
}

.cell-label {
    position: absolute;
    inline-size: 1px;
    block-size: 1px;
    overflow: hidden;
    clip-path: inset(50%);
}
</style>
