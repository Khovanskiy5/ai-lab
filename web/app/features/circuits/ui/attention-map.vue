<script setup lang="ts">
import { computed, type DirectiveBinding, ref, watch } from "vue";

import { percent } from "../../../contracts/trace";
import type { Path } from "../model/results";

const { data, layer, head, threshold } = defineProps<{
    /** Веса всех запросов одной фразы. */
    data: Path;
    /** Номер блока с единицы. */
    layer: number;
    /** Номер головы с единицы. */
    head: number;
    /** Минимальный видимый вес в процентах. */
    threshold: number;
}>();
const matrix = computed(() => data.maps[layer - 1]?.[head - 1] ?? []);
const query = ref(0);
const key = ref(0);
const scale = 100;
const selected = computed(() => matrix.value[query.value]?.[key.value]);
function choose(row: number, column: number): void {
    query.value = row;
    key.value = column;
}
function label(index: number): string {
    return `${String(index + 1)} · ${data.tokens[index] ?? ""}`;
}
function describe(row: number, column: number, weight: number): string {
    return `${label(row)} → ${label(column)}: ${percent(weight)}`;
}
function vWeight(element: HTMLElement, { value: weight }: DirectiveBinding<number>): void {
    const opacity = String(Math.sqrt(weight) * scale);
    element.style.setProperty(
        "--weight",
        `color-mix(in srgb, var(--color-action) ${opacity}%, var(--color-paper))`,
    );
}
watch(
    () => data.tokens.length,
    (size) => {
        choose(size - 1, 0);
    },
    { immediate: true },
);
</script>
<template>
    <div class="matrix">
        <p v-if="selected !== undefined" aria-live="polite">{{ describe(query, key, selected) }}</p>

        <table>
            <thead>
                <tr>
                    <th>Запрос ↓</th>
                    <th v-for="(_, i) in data.tokens" :key="i" scope="col">{{ label(i) }}</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(row, i) in matrix" :key="i">
                    <th scope="row">{{ label(i) }}</th>
                    <td v-for="(weight, j) in row" :key="j">
                        <button
                            v-if="j <= i && weight * scale >= threshold"
                            v-weight="weight"
                            type="button"
                            :aria-pressed="query === i && key === j"
                            :title="describe(i, j, weight)"
                            :aria-label="describe(i, j, weight)"
                            @click="() => choose(i, j)"
                        >
                            {{ percent(weight) }}
                        </button>
                        <span v-else>{{ j > i ? "—" : "·" }}</span>
                    </td>
                </tr>
            </tbody>
        </table>
    </div>
</template>
<style scoped>
.matrix {
    min-inline-size: 0;
    max-block-size: 25rem;
    overflow: auto;
}
table {
    font-size: 0.8125rem;
    border-spacing: 0.2rem;
}
th {
    min-inline-size: 5.25rem;
    vertical-align: middle;
    background: var(--color-paper);
    padding: 0.375rem;
}
th:first-child {
    position: sticky;
    inset-inline-start: 0;
    text-align: start;
    max-inline-size: 7rem;
}
thead th {
    position: sticky;
    inset-block-start: 0;
    z-index: 1;
}
thead th:first-child {
    z-index: 2;
}
td {
    text-align: center;
    padding: 0;
}
button {
    min-inline-size: 4.875rem;
    inline-size: 100%;
    padding: 0.1875rem;
    font-size: inherit;
    white-space: nowrap;
}
button::before {
    content: "";
    display: block;
    block-size: 0.75rem;
    background: var(--weight);
    border-radius: 0.125rem;
}
</style>
