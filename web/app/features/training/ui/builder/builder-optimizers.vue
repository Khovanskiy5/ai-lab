<script setup lang="ts">
import type { Result } from "../../model/builder";
import { fmt } from "../../model/numbers";

const { result, ...status } = defineProps<{
    /** Текущий снимок модели. */
    result: Result;
    /** Запросы к модели временно недоступны. */
    disabled: boolean;
}>();
const emit = defineEmits<{ request: [options: Record<string, unknown>] }>();
function compare(): void {
    emit("request", { operation: "compare" });
}
</script>

<template>
    <h3>Как быстро учатся три оптимизатора?</h3>
    <p>
        Три независимых запуска с нуля: одинаковые веса, фразы, маски dropout и скорость
        {{ fmt(result.config.rate) }}. Снижение весов — 0,01. Сравниваем ошибку без dropout. Ваш шаг
        останется на месте.
    </p>
    <div v-if="result.comparison" class="table-scroll">
        <table>
            <thead>
                <tr>
                    <th>Алгоритм</th>
                    <th>Старт</th>
                    <th>Шаг 1</th>
                    <th>Шаг 10</th>
                    <th>Верно на шаге 10</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="row in result.comparison" :key="row.optimizer">
                    <td>{{ row.optimizer }}</td>
                    <td>{{ fmt(row.start) }}</td>
                    <td>{{ fmt(row.first) }}</td>
                    <td>{{ fmt(row.loss) }}</td>
                    <td>{{ row.correct }} / {{ result.predictions.length }}</td>
                </tr>
            </tbody>
        </table>
    </div>
    <button v-else type="button" :disabled="status.disabled" @click="compare">
        Выполнить по 10 шагов
    </button>
    <p>
        Здесь сравниваются конкретные настройки. Для другого алгоритма лучшая скорость может
        отличаться.
    </p>
</template>

<style scoped src="../../styles/inspection.css"></style>
