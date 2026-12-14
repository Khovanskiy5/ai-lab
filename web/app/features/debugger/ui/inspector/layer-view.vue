<script setup lang="ts">
import { computed } from "vue";

import { type Frame, type Pass, percent } from "../../../../contracts/trace";
import HeadWeights from "./head-weights.vue";

const { frame, pass, index, masked, count } = defineProps<{
    /** Запись вычислений слоя для текущего токена. */
    frame: Frame;
    /** Проход генерации для выбранного токена. */
    pass: Pass;
    /** Номер слоя, начиная с единицы. */
    index: number;
    /** Номер отключённой головы или ноль. */
    masked: number;
    /** Количество слоёв модели. */
    count: number;
}>();
const stages = computed(() => [
    {
        title: "Вход",
        reading: frame.before,
        note: index === 1 ? "Числовая запись токена" : "Из предыдущего слоя",
    },
    { title: "Внимание", reading: frame.middle, note: "Смешивает данные токенов" },
    {
        title: "Выход",
        reading: frame.end,
        note: frame.bypass === true ? "Вход без изменений" : "MLP добавляет поправку",
    },
]);
</script>

<template>
    <div class="row between">
        <h2>Слой {{ index }}</h2>
        <strong v-if="frame.bypass">Пропущен</strong
        ><strong v-else-if="masked">Голова {{ masked }} отключена</strong
        ><span v-else>{{ frame.end ? "Обработан" : "После внимания" }}</span>
    </div>
    <p v-if="pass.target">
        Следим за итоговым токеном <code>{{ pass.target }}</code
        >. Чем ближе место к первому, тем выше этот вариант в списке.
    </p>
    <p v-else>
        Пока видны только промежуточные лидеры. После выхода модели появится путь итогового токена.
    </p>
    <div class="stages">
        <div v-for="stage in stages" :key="stage.title" class="stage">
            <b>{{ stage.title }}</b
            ><small>{{ stage.note }}</small>
            <template v-if="stage.reading">
                <template v-if="stage.reading.score !== undefined">
                    <strong>{{ percent(stage.reading.score) }}</strong
                    ><span>Место {{ stage.reading.rank }}</span>
                </template>
                <small>Лидер · {{ percent(stage.reading.top[0]![1]) }}</small>
                <code>{{ stage.reading.top[0]![0] }}</code>
            </template>
            <span v-else>{{ frame.bypass ? "Нет расчёта" : "Ожидание…" }}</span>
        </div>
    </div>
    <p>
        Промежуточные варианты — оценка через выход модели (logit lens), а не её решения.
        {{
            index === count
                ? "Здесь выход блока соответствует финальному чтению."
                : "Настоящий прогноз появляется только после последнего слоя."
        }}
    </p>
    <details>
        <summary>Пять вариантов на каждом шаге</summary>
        <div class="stages">
            <div v-for="stage in stages" :key="stage.title" class="stage">
                <b>{{ stage.title }}</b>
                <div v-for="([token, probability], i) in stage.reading?.top" :key="i" class="pair">
                    <code>{{ token }}</code
                    ><span>{{ percent(probability) }}</span>
                </div>
            </div>
        </div>
    </details>
    <HeadWeights v-if="frame.attention" :frame="frame" :pass="pass" :masked="masked" />
</template>
