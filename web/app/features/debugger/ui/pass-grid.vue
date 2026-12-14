<script setup lang="ts">
import { computed, type DirectiveBinding, ref } from "vue";

import { type Frame, percent, type Reading, type Run } from "../../../contracts/trace";
import TermHint from "../../tutorial/ui/term-hint.vue";

const { run, count, offset, layer } = defineProps<{
    /** Запуск, для которого показываются данные. */
    run: Run;
    /** Количество слоёв модели. */
    count: number;
    /** Индекс выбранного прохода в запуске. */
    offset: number;
    /** Номер выбранного слоя, начиная с единицы. */
    layer: number;
}>();
const emit = defineEmits<{ inspect: [target: { offset: number; layer: number }] }>();
const view = ref("rank");
function label(leader: string, rank?: number): string {
    if (view.value === "leader") {
        return leader;
    }
    return rank !== undefined && rank > 0 ? String(rank) : "…";
}
function intensity(rank?: number): number {
    return rank !== undefined && rank > 0 ? 1 / (1 + Math.log10(rank)) : 0;
}
function caption(offset: number, index: number, reading: Reading, phase: string): string {
    const leader = reading.top[0]?.[0] ?? "—";
    const suffix =
        reading.rank !== undefined && reading.rank > 0 && reading.score !== undefined
            ? ` · итоговый токен: место ${String(reading.rank)}, ${percent(reading.score)}`
            : "";
    const position = `Шаг ${String(offset + 1)} · слой ${String(index)}`;
    return `${position} · ${phase} · лидер ${leader}${suffix}`;
}
function leader(reading: Reading): string {
    return reading.top[0]?.[0] ?? "—";
}
function cell(
    frame: Frame | undefined,
    offset: number,
    index: number,
): { text: string; note: string; intensity: number } {
    const empty = { text: "—", note: "Нет записи", intensity: 0 };
    if (!frame) {
        return empty;
    }
    const reading = frame.end ?? frame.middle;
    if (!reading) {
        return empty;
    }
    const rank = reading.rank;
    const text = frame.bypass === true ? "Пропуск" : label(leader(reading), rank);
    const note = caption(offset, index, reading, frame.end ? "выход" : "внимание");
    return { text, note, intensity: frame.bypass === true ? 0 : intensity(rank) };
}
const rows = computed(() =>
    Array.from({ length: count }, (_, i) =>
        run.passes.map((pass, j) => cell(pass.layers[i], j, i + 1)),
    ),
);
const contrast = 28;
function vIntensity(element: HTMLElement, binding: DirectiveBinding<number>): void {
    element.style.setProperty("--intensity", `${String(binding.value * contrast)}%`);
}
</script>
<template>
    <div class="row between">
        <h2>Как менялся прогноз на каждом этапе <TermHint name="pass" /></h2>
        <select v-model="view" aria-label="Содержимое таблицы">
            <option value="rank">Место итогового токена</option>
            <option value="leader">Лидер чтения</option>
        </select>
    </div>
    <p>
        Один столбец — один новый токен. Читайте сверху вниз. Чем насыщеннее фон, тем ближе итоговый
        токен к первому месту. «…» — ждём результата, «—» — слой ещё не пройден. Нажмите ячейку,
        чтобы открыть её.
    </p>
    <div class="scroll-grid">
        <table>
            <thead>
                <tr>
                    <th>Слой</th>
                    <th v-for="(pass, i) of run.passes" :key="i" scope="col">
                        {{ i + 1 }} · {{ pass.target ?? "…" }}
                    </th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(row, i) in rows" :key="i">
                    <th scope="row">{{ i + 1 }}</th>
                    <td v-for="(item, j) in row" :key="j">
                        <button
                            v-intensity="item.intensity"
                            type="button"
                            :aria-label="item.note"
                            :title="item.note"
                            :aria-pressed="layer === i + 1 && offset === j"
                            :disabled="!run.passes[j]?.layers[i]"
                            @click="() => emit('inspect', { offset: j, layer: i + 1 })"
                        >
                            {{ item.text }}
                        </button>
                    </td>
                </tr>
            </tbody>
        </table>
    </div>
</template>
<style scoped>
.scroll-grid {
    max-height: 405px;
    overflow: auto;
}
table {
    border-spacing: 3px;
}
th {
    position: sticky;
    left: 0;
    background: var(--color-paper);
    padding: 4px;
}
th:first-child {
    min-inline-size: 3.25rem;
    white-space: nowrap;
}
thead th:first-child {
    left: 0;
    z-index: 2;
}
thead th {
    top: 0;
    left: auto;
    z-index: 1;
    max-width: 145px;
}
td {
    padding: 0;
}
td button {
    background: color-mix(in srgb, var(--color-bar) var(--intensity), var(--color-paper));
    min-width: 100%;
    width: clamp(5.25rem, 21vw, 7rem);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    padding: 5px;
}
td button[aria-pressed="true"] {
    outline: 2px solid var(--color-action);
    outline-offset: -2px;
}
</style>
