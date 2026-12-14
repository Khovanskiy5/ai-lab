<script setup lang="ts">
import { computed, ref } from "vue";

import { type Frame, type Pass, percent } from "../../../../contracts/trace";

const { frame, pass, masked } = defineProps<{
    /** Запись вычислений слоя для текущего токена. */
    frame: Frame;
    /** Проход генерации для выбранного токена. */
    pass: Pass;
    /** Номер отключённой головы или ноль. */
    masked: number;
}>();
const head = ref(0);
const weights = computed(() => {
    const heads = frame.attention ?? [];
    if (!heads.length) {
        return [];
    }
    if (head.value) {
        return heads[head.value - 1] ?? [];
    }
    const enabled = heads.filter((_, i) => i + 1 !== masked);
    return pass.tokens.map(
        (_, i) => enabled.reduce((sum, h) => sum + (h[i] ?? 0), 0) / enabled.length,
    );
});
</script>
<template>
    <hr />
    <div class="row between">
        <h3>Откуда берутся данные?</h3>
        <select v-model="head" aria-label="Голова внимания">
            <option :value="0">Среднее активных голов</option>
            <option v-for="i in frame.attention?.length" :key="i" :value="i">
                {{ `Голова ${i}${masked === i ? " · отключена" : ""}` }}
            </option>
        </select>
    </div>
    <p>
        Веса внимания последнего токена <code>{{ pass.tokens.at(-1) }}</code
        >. Головами называют параллельные расчёты внимания. Большой вес не доказывает влияние на
        ответ.
    </p>
    <p v-if="head && head === masked">
        Показаны исходные веса. Выход этой головы обнулён перед объединением голов.
    </p>
    <div class="weights">
        <div
            v-for="(weight, i) in weights"
            :key="i"
            class="weight"
            :title="`Позиция ${i + 1}: ${percent(weight)}`"
        >
            <code>{{ pass.tokens[i] }}</code>
            <svg
                viewBox="0 0 1 1"
                preserveAspectRatio="none"
                width="100%"
                height="10"
                aria-hidden="true"
            >
                <rect :width="weight" height="1" fill="var(--color-bar)" />
            </svg>
            <span>{{ percent(weight) }}</span>
        </div>
    </div>
    <details>
        <summary>Числа внутри слоя · изменения и нейроны</summary>
        <p>
            Длина вектора на входе: {{ frame.before.norm.toFixed(3) }}. Размер добавки внимания:
            {{ frame.attention_delta?.toFixed(3) }}. Добавка MLP:
            {{ frame.mlp_delta?.toFixed(3) ?? "ещё не рассчитана" }}. Используется евклидова норма.
        </p>
        <template v-if="frame.neurons">
            <p>
                Восемь самых больших по модулю активаций MLP перед выходной проекцией, последняя
                позиция. Номера с нуля. Это не рейтинг важности.
            </p>
            <div class="row">
                <code v-for="[id, value] in frame.neurons" :key="id"
                    >№{{ id }} · {{ value.toFixed(3) }}</code
                >
            </div>
        </template>
    </details>
</template>
