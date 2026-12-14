<script setup lang="ts">
const prediction = defineModel<string>({ required: true });
const { chosen } = defineProps<{
    /** Вычисление ещё не завершено. */
    busy: boolean;
    /** Номер исследуемого слоя. */
    chosen: number;
    /** Выбранный моделью фрагмент. */
    target: string | undefined;
}>();
const emit = defineEmits<{ test: [trial: { layer: number; guess: string }] }>();
function test(): void {
    emit("test", { layer: chosen, guess: prediction.value });
}
</script>
<template>
    <h3>Изменится ли лидер, если убрать слой?</h3>
    <p>
        Сначала сделайте прогноз. Затем мы закрепим текущий запуск и повторим ту же фразу без одного
        слоя. Изменение проверяет конкретный пример, а не назначение слоя вообще.
    </p>
    <div class="row">
        <button
            v-for="answer in ['Сменится', 'Останется тем же']"
            :key="answer"
            type="button"
            :aria-pressed="prediction === answer"
            @click="() => (prediction = answer)"
        >
            {{ answer }}</button
        ><button
            type="button"
            class="primary"
            :disabled="!prediction || busy || !target"
            @click="test"
        >
            Проверить без слоя {{ chosen }}
        </button>
    </div>
</template>
