<script setup lang="ts">
defineProps<{
    /** Число токенов на входе. */
    size: number;
    /** Длина вектора токена. */
    width: number;
    /** Число слоёв трансформера. */
    count: number;
    /** Номер исследуемого слоя. */
    chosen: number;
    /** Выбранный моделью фрагмент. */
    target: string | undefined;
}>();
const emit = defineEmits<{ go: [step: number] }>();
const STEPS = { tokens: 1, attention: 2, network: 3, prediction: 4 };
function tokens(): void {
    emit("go", STEPS.tokens);
}
function attention(): void {
    emit("go", STEPS.attention);
}
function network(): void {
    emit("go", STEPS.network);
}
function prediction(): void {
    emit("go", STEPS.prediction);
}
</script>
<template>
    <div class="pipeline">
        <button type="button" @click="tokens">Фрагментов: {{ size }} · по {{ width }} чисел</button
        ><span>→</span>
        <div>
            <small>Этап обработки: слой {{ chosen }} из {{ count }}</small>
            <div class="row">
                <button type="button" @click="attention">Учесть контекст</button>
                <span>→</span> <button type="button" @click="network">Уточнить числа</button>
            </div>
        </div>
        <span>→</span>
        <button type="button" @click="prediction">Прогноз → {{ target ?? "…" }}</button>
    </div>
</template>
<style scoped>
.pipeline {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    font-size: 14px;
}
.pipeline > div {
    border: 1px dashed var(--color-muted);
    padding: 10px;
    border-radius: 10px;
}
.pipeline small {
    display: block;
    margin-bottom: 6px;
}
.pipeline > span {
    font-size: 20px;
}
@media (max-width: 850px) {
    .pipeline {
        flex-direction: column;
        align-items: stretch;
        gap: 4px;
    }
    .pipeline > span {
        display: none;
    }
}
</style>
