<script setup lang="ts">
import { computed } from "vue";

import { type Pass, percent, type Reading } from "../../../../contracts/trace";
import { leader, number } from "../../model/network";

const { pass } = defineProps<{
    /** Проход генерации со всеми доступными чтениями последней позиции. */
    pass: Pass;
}>();
function row(name: string, reading: Reading | undefined): { name: string; reading: Reading }[] {
    return reading ? [{ name, reading }] : [];
}
const rows = computed(() => [
    ...row("Вход", pass.input),
    ...pass.layers.flatMap((frame, i) => {
        const prefix = `${String(i + 1)} · `;
        const output = frame.bypass === true ? "пропуск" : "выход";
        return [...row(`${prefix}внимание`, frame.middle), ...row(prefix + output, frame.end)];
    }),
]);
</script>
<template>
    <details>
        <summary>Все этапы в числах ({{ rows.length }})</summary>
        <div class="scroll">
            <table>
                <thead>
                    <tr>
                        <th>Этап</th>
                        <th>Длина</th>
                        <th>Лидер</th>
                        <th v-if="pass.target !== undefined">
                            Место и вероятность «{{ pass.target }}»
                        </th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="{ name, reading } in rows" :key="name">
                        <th scope="row">{{ name }}</th>
                        <td>{{ number(reading.norm) }}</td>
                        <td>{{ leader(reading) }}</td>
                        <td v-if="pass.target !== undefined">
                            {{ reading.rank ?? "—" }} ·
                            {{ reading.score === undefined ? "—" : percent(reading.score) }}
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
    </details>
</template>
<style scoped>
details {
    margin-block-start: 0.75rem;
}
.scroll {
    max-block-size: 21rem;
    overflow: auto;
}
table {
    inline-size: 100%;
    font-size: 0.8125rem;
}
th,
td {
    padding: 0.25rem;
    text-align: start;
    border-block-end: 1px solid var(--color-edge);
}
</style>
