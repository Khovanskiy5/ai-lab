<script setup lang="ts">
import type { TrainingComparison } from "../../../../contracts/lab";
import { type Topic, topics } from "../../model/comparison";
import { loss as fmt } from "../../model/numbers";

const topic = defineModel<Topic>({ required: true });
defineProps<{
    /** Результаты всех семи запусков. */
    result: TrainingComparison;
}>();
</script>

<template>
    <div role="group" class="row" aria-label="Что сравнить">
        <button
            v-for="(name, key) in topics"
            :key="key"
            type="button"
            :aria-pressed="topic === key"
            @click="() => (topic = key)"
        >
            {{ name }}
        </button>
    </div>
    <p v-if="topic === 'all'">
        Выберите метод над графиком, чтобы сравнить его с базой. Ранняя остановка идёт по линии базы
        до остановки. Ромб отмечает сохранённые веса.
    </p>
    <p v-else-if="topic === 'early'">
        Если ошибка проверки не уменьшается {{ result.settings.patience }} шагов подряд, прекращаем
        обучение и возвращаем лучшие сохранённые веса. Ромб показывает, к какому шагу вернулись.
        Синяя линия продолжается для сравнения с базой.
    </p>
    <p v-else-if="topic === 'dropout'">
        При обучении случайно обнуляем часть значений внутри блока с вероятностью
        {{ result.settings.dropout }} %. Модели приходится обходиться без некоторых подсказок. При
        проверке ничего не отключаем.
    </p>
    <p v-else-if="topic === 'decay'">
        На каждом шаге AdamW немного уменьшает веса в сторону нуля. Коэффициент
        {{ fmt(result.settings.decay / 100) }} при скорости обучения 0,01 даёт множитель
        {{
            (1 - result.settings.decay / 10000).toLocaleString("ru-RU", {
                maximumFractionDigits: 4,
            })
        }}
        до поправки по градиенту. У базы коэффициент нулевой.
    </p>
    <p v-else-if="topic === 'data'">
        Обе модели получают по восемь строк за шаг. Одна видит копии одной и той же строки, другая —
        {{ result.settings.count }} разных текстов по кругу. Слова и длина одинаковы, меняется
        порядок.
    </p>
    <p v-else>
        Ширина — сколько чисел описывают один символ внутри модели. Везде один блок и две головы.
        Сравните, на каком шаге проверочная ошибка перестаёт уменьшаться у каждой модели.
    </p>
</template>
