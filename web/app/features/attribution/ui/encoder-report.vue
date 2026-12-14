<script setup lang="ts">
import { decimal } from "../../../contracts/lab";
import { percent } from "../../../contracts/trace";
import type { Trial } from "../model/attribution";

defineProps<{
    /** Качество восстановления на обучающей выборке. */ sae: NonNullable<Trial["sae"]>;
}>();
</script>

<template>
    <section>
        <h3>Что восстановил автоэнкодер</h3>
        <p>
            Словарь из {{ sae.width }} направлений · {{ sae.steps }} шагов. Из положительных
            активаций оставляем до {{ sae.k }} на позицию. В среднем активны
            {{ decimal(sae.l0) }} (L₀). Ни разу не сработали: {{ sae.dead }}.
        </p>
        <p>
            Объяснённая доля дисперсии: <b>{{ percent(sae.explained) }}</b
            >. Средний квадрат ошибки на одну координату: {{ decimal(sae.mse) }} против
            {{ decimal(sae.baseline_mse) }} при замене средним. Отрицательная доля означает, что
            среднее точнее.
        </p>
        <small>
            Оценка на обучающей выборке, не на новых текстах. При каждом запуске словарь обучается
            заново с тем же начальным зерном. После смены выборки, слоя или обучения номера
            признаков несопоставимы.
        </small>
    </section>
</template>
