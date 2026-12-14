<script setup lang="ts">
import { computed, ref } from "vue";

import { studio } from "../../workbench/model/studio";
import { session } from "../model/session";

const {
    points,
    layer_count: layers,
    active,
    current,
    cursor,
    busy,
    toggle,
    selected_layer: layer,
    inspect,
    selected_pass: offset,
} = session();
const { reveal } = studio();
const query = ref("");
const matches = computed(() =>
    Array.from({ length: layers.value }, (_, i) => i + 1).filter((i) =>
        `Слой ${String(i)} ${leader(i)}`.toLowerCase().includes(query.value.trim().toLowerCase()),
    ),
);
function select(index: number): void {
    inspect(offset.value, index);
    reveal();
}
function clear(): void {
    points.value = [];
}
function leader(index: number): string {
    const frame = current.value?.layers[index - 1];
    if (!frame) {
        return "—";
    }
    if (frame.bypass === true) {
        return "Пропуск";
    }
    return (frame.end ?? frame.middle)?.top[0]?.[0] ?? "—";
}
</script>
<template>
    <section>
        <div class="row between">
            <h2>Слои</h2>
            <button type="button" class="link" :disabled="!points.length" @click="clear">
                Снять точки ({{ points.length }})
            </button>
        </div>
        <input
            v-model="query"
            type="search"
            aria-label="Найти слой или лидера"
            placeholder="Слой или лидер…"
        />
        <p>Кружок ставит точку останова.</p>
        <p v-if="!matches.length">Совпадений нет.</p>
        <div class="layers">
            <div
                v-for="i in matches"
                :key="i"
                class="layer"
                :class="{ here: active === current && cursor === i && busy }"
            >
                <button
                    type="button"
                    class="point"
                    :aria-label="`Точка останова после слоя ${i}`"
                    :aria-pressed="points.includes(i)"
                    @click="() => toggle(i)"
                >
                    <svg width="16" height="16" viewBox="0 0 16 16">
                        <circle cx="8" cy="8" r="5" stroke="currentColor" stroke-width="2" />
                    </svg>
                </button>
                <button
                    type="button"
                    class="reading"
                    :aria-pressed="layer === i"
                    @click="() => select(i)"
                >
                    <b>{{ i }}</b>
                    <span>{{ leader(i) }}</span>
                </button>
            </div>
        </div>
    </section>
</template>
<style scoped>
input {
    inline-size: 100%;
    margin-block-start: 0.5rem;
    padding: 0.4rem;
    font: inherit;
    background: var(--color-bg);
    color: var(--color-ink);
    border: 1px solid var(--color-edge);
    border-radius: 0.375rem;
}
.layers {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 0.25rem;
}
.layer {
    display: grid;
    grid-template-columns: 1.75rem minmax(0, 1fr);
    gap: 0.25rem;
    border-inline-start: 3px solid transparent;
}
.layer.here {
    border-color: var(--color-action);
}
.point {
    display: grid;
    place-items: center;
    padding: 0;
    color: var(--color-muted);
    border: 0;
}
.point svg {
    fill: none;
}
.point[aria-pressed="true"] svg {
    color: var(--color-accent);
    fill: currentcolor;
}
.point:focus-visible {
    color: var(--color-action);
}
@media (hover: hover) {
    .point:hover {
        color: var(--color-action);
        background: var(--color-wash);
    }
}
.reading {
    display: grid;
    grid-template-columns: 1.25rem minmax(0, 1fr);
    align-items: center;
    gap: 0.5rem;
    min-block-size: 2.25rem;
    padding: 0.375rem;
    text-align: start;
    font-variant-numeric: tabular-nums;
}
.reading b {
    text-align: end;
    white-space: nowrap;
}
.reading span {
    font: 0.8125rem/1.5 var(--font-mono);
    overflow-wrap: anywhere;
}
@media (pointer: coarse) {
    .layer {
        grid-template-columns: 2.5rem minmax(0, 1fr);
    }
    .reading {
        min-block-size: 2.75rem;
    }
}
</style>
