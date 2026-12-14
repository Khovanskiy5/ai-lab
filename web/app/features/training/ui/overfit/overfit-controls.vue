<script setup lang="ts">
import { computed, ref } from "vue";

import type { LabRequest } from "../../../../contracts/lab";
import example from "../../../../data/overfit.json";
import { visible } from "../../model/numbers";

const { ...status } = defineProps<{
    /** Поддерживается обучение на своих фразах. */
    live: boolean;
    /** Можно отправить запрос. */
    ready: boolean;
    /** Ожидается результат обучения. */
    pending: boolean;
}>();
const emit = defineEmits<{ request: [request: LabRequest]; restore: [] }>();
const train = ref(example.train);
const validation = ref(example.validation);
const position = ref(Array.from(example.prefix).length);
const symbols = computed(() => Array.from(validation.value));
function reset(): void {
    train.value = example.train;
    validation.value = example.validation;
    position.value = Array.from(example.prefix).length;
    emit("restore");
}
function calculate(): void {
    if (!status.ready || position.value >= symbols.value.length) {
        return;
    }
    emit("request", {
        kind: "overfit",
        prompt: train.value,
        validation: validation.value,
        position: position.value,
    });
}
</script>

<template>
    <details>
        <summary>Проверить на своих фразах</summary>
        <form v-if="status.live" @submit.prevent="calculate">
            <p>
                Каждый запуск создаёт отдельную модель с одинаковыми начальными условиями для одного
                и того же алфавита. Qwen и «Свой трансформер» не меняются.
            </p>
            <label
                >Учебный текст (4–128 символов, от 2 до 48 разных)<input
                    v-model="train"
                    required
                    minlength="4"
                    maxlength="128"
            /></label>
            <label
                >Проверочный текст (только знакомые символы)<input
                    v-model="validation"
                    required
                    minlength="2"
                    maxlength="128"
            /></label>
            <div class="row">
                <label
                    >Какой знак наблюдать?
                    <select v-model="position">
                        <option v-for="(c, i) in symbols.slice(1)" :key="i" :value="i + 1">
                            {{ `${i + 2} · ${visible(c)}` }}
                        </option>
                    </select></label
                >
                <button
                    type="submit"
                    class="primary"
                    :aria-disabled="!status.ready || position >= symbols.length"
                >
                    Обучить 50 шагов
                </button>
                <button type="button" :disabled="status.pending" @click="reset">
                    Вернуть пример
                </button>
            </div>
            <p>
                Попробуйте поставить одинаковые тексты. Что теперь можно узнать по проверочной
                линии?
            </p>
        </form>
        <p v-else>
            Для новых расчётов перезапустите start.command. Готовый пример работает без перезапуска.
        </p>
    </details>
</template>

<style scoped>
input {
    display: block;
    width: 100%;
    margin: 6px 0 14px;
}
</style>
