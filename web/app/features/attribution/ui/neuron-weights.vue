<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { decimal } from "../../../contracts/lab";
import { type Microscope, strongest } from "../model/microscope";

const { probe } = defineProps<{
    /** Веса обеих ветвей и векторы на выходе проекции. */ probe: Microscope;
}>();
const index = ref(0);
const width = computed(() => probe.source.length);
const rows = computed(
    () =>
        [
            ["Слагаемое нейрона", probe.original.term, probe.altered.term],
            ["Выход всей MLP", probe.original.output, probe.altered.output],
        ] as const,
);
function number(column: number[]): string {
    const entry = column[index.value];
    return entry === undefined ? "—" : decimal(entry);
}
function peak(): void {
    index.value = strongest(probe.original.term);
}
function choose(event: Event): void {
    if (event.target instanceof HTMLInputElement) {
        index.value = Math.max(
            0,
            Math.min(width.value - 1, Math.trunc(Number(event.target.value))),
        );
    }
}
watch(() => probe, peak, { immediate: true });
</script>
<template>
    <details>
        <summary>Входящие и исходящие веса · {{ width }} координат</summary>
        <p>
            Две строки входных весов дают gate и up при умножении на входной вектор. Один столбец
            выходных весов задаёт направление добавки. Индексы начинаются с нуля.
        </p>
        <div class="row">
            <label
                >Координата от 0 до {{ width - 1 }}
                <input type="number" min="0" :max="width - 1" :value="index" @change="choose" />
            </label>
            <button type="button" @click="peak">Максимум по модулю до правки</button>
        </div>
        <p>
            Вход[{{ index }}] = {{ number(probe.source) }} · вес gate =
            {{ number(probe.gate_weights) }} · вес up = {{ number(probe.up_weights) }} · выходной
            вес = {{ number(probe.outgoing) }}.
        </p>
        <div class="scroll">
            <table aria-label="Вклад нейрона в выбранную координату выхода">
                <thead>
                    <tr>
                        <th>Координата {{ index }}</th>
                        <th>До</th>
                        <th>После</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="[title, before, after] in rows" :key="title">
                        <th>{{ title }}</th>
                        <td>{{ number(before) }}</td>
                        <td>{{ number(after) }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
        <p>
            Слагаемое = активация × выходной вес. Это вклад в одну координату MLP, а не в
            вероятность токена. Прогноз проверяется отдельным проходом.
        </p>
    </details>
</template>
<style scoped src="../../../styles/tables.css"></style>
<style scoped>
details {
    margin-block: 0.875rem;
}
</style>
