<script setup lang="ts">
import { decimal } from "../../../contracts/lab";
import type { Sample } from "../model/experiment";

defineProps<{
    /** Активации при одинаковых координатах. */
    comparison: Sample[];
    /** Исходное значение веса. */
    weight: number;
}>();
</script>

<template>
    <div class="comparison">
        <table class="report" aria-label="Сравнение вкладов веса">
            <thead>
                <tr>
                    <th>Фраза</th>
                    <th>Активация</th>
                    <th>Вес</th>
                    <th>Вклад</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="entry in comparison" :key="entry.prompt">
                    <th scope="row">{{ entry.prompt }}</th>
                    <td>{{ decimal(entry.activation) }}</td>
                    <td>{{ decimal(weight) }}</td>
                    <td>{{ decimal(entry.activation * weight) }}</td>
                </tr>
            </tbody>
        </table>
    </div>
</template>

<style scoped>
.comparison {
    overflow: auto;
}

.comparison th:first-child {
    text-align: start;
    min-inline-size: 9em;
    overflow-wrap: anywhere;
    white-space: pre-wrap;
}
</style>
