<script setup lang="ts">
import type { Stage } from "../../model/builder";
import { fmt, percent } from "../../model/numbers";

const { stage, tokens } = defineProps<{
    /** Вектор на выбранной остановке. */
    stage: Stage;
    /** Слова первого учебного примера. */
    tokens: string[];
}>();
</script>

<template>
    <div v-if="stage.attention" class="table-scroll">
        <table>
            <caption>
                Куда смотрит последняя позиция
            </caption>
            <thead>
                <tr>
                    <th>Слово</th>
                    <th v-for="i in stage.attention.length" :key="i">Голова {{ i }}</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(word, i) in tokens" :key="i">
                    <td>{{ word }}</td>
                    <td v-for="(head, h) in stage.attention" :key="h">
                        {{ percent(head[i]) }}
                    </td>
                </tr>
            </tbody>
        </table>
    </div>
    <div class="table-scroll vector-list">
        <table>
            <thead>
                <tr>
                    <th>Координата</th>
                    <th>Значение</th>
                    <th>Градиент</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="(value, i) in stage.values" :key="i">
                    <td>{{ i }}</td>
                    <td>{{ fmt(value) }}</td>
                    <td>{{ fmt(stage.derivatives?.[i]) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped src="../../styles/inspection.css"></style>

<style scoped>
.vector-list {
    max-height: 360px;
    margin-top: 8px;
}
.vector-list thead {
    position: sticky;
    top: 0;
    background: var(--color-paper);
}
</style>
