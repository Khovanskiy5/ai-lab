<script setup lang="ts">
import { percent } from "../../../../contracts/trace";
import { loss, visible } from "../../model/numbers";
import type { Run } from "../../model/overfit";

defineProps<{
    /** Полная запись запуска и ожидаемый символ. */
    run: Run;
}>();
</script>

<template>
    <details>
        <summary>Все шаги и формула ошибки</summary>
        <p>
            Для каждой позиции после первой берём −ln вероятности правильного символа и усредняем по
            тексту. На вход подаётся верное начало фразы. Чем увереннее неправильный прогноз, тем
            больше ошибка.
        </p>
        <div class="scroll">
            <table>
                <thead>
                    <tr>
                        <th>Шаг</th>
                        <th>Учёба</th>
                        <th>Проверка</th>
                        <th>Прогноз</th>
                        <th>Шанс «{{ visible(run.expected) }}»</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(row, i) in run.history" :key="i">
                        <th scope="row">{{ i }}</th>
                        <td>{{ loss(row.train) }}</td>
                        <td>{{ loss(row.validation) }}</td>
                        <td>{{ visible(row.prediction) }}</td>
                        <td>{{ percent(row.correct) }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </details>
</template>

<style scoped>
.scroll {
    overflow: auto;
    max-height: 300px;
}
table {
    border-collapse: collapse;
    width: 100%;
    text-align: right;
}
th,
td {
    padding: 6px;
    border-bottom: 1px solid var(--color-edge);
}
thead th {
    position: sticky;
    top: 0;
    background: var(--color-paper);
}
</style>
