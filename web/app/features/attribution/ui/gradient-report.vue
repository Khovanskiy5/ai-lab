<script setup lang="ts">
import { decimal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import type { Gradient } from "../model/attribution";

defineProps<{
    /** Оценка градиента и проверка полноты. */ gradient: Gradient;
}>();
</script>

<template>
    <p>
        Логит цели: {{ decimal(gradient.logit) }} · вероятность
        {{ percent(gradient.before.probability) }}.
    </p>
    <template v-if="gradient.integrated">
        <h3>Проверка полноты · {{ gradient.steps }} шагов</h3>
        <p>
            От
            {{ gradient.baseline === "space" ? "векторов пробела" : "нулевых векторов" }}
            до входа по прямой. Логит в начале: {{ decimal(gradient.start!) }}. Реальная разница:
            <b>{{ decimal(gradient.difference!) }}</b
            >. Сумма вкладов: <b>{{ decimal(gradient.estimate!) }}</b
            >. Абсолютная ошибка: <b>{{ decimal(gradient.error!) }}</b
            >.
        </p>
        <p
            v-if="gradient.error! > Math.max(0.01, Math.abs(gradient.difference!) / 10)"
            role="status"
        >
            <strong>Оценка ненадёжна.</strong> Сумма вкладов расходится с измерением больше чем на
            10 % и на 0,01 логита. Откройте «Проверка заменой», чтобы измерить эффект каждой позиции
            отдельным проходом.
        </p>
        <p>
            Интеграл оценён по серединам отрезков. Попробуйте другое число шагов: даже при небольшой
            ошибке суммы отдельные вклады могут быть неточными. Смена начала пути меняет и сам
            вопрос сравнения.
        </p>
    </template>
</template>
