<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { defaults, matches, type Result, sample, tasks } from "../../model/builder";
import { check, estimate, MODULUS, plan } from "../../model/builder-graph";
import { fmt, memory } from "../../model/numbers";
import BuilderSettings from "./builder-settings.vue";

const { result, ...status } = defineProps<{
    /** Текущий снимок модели. */
    result: Result | undefined;
    /** Запросы к модели временно недоступны. */
    disabled: boolean;
}>();
const emit = defineEmits<{ request: [options: Record<string, unknown>] }>();

const LIMIT = 16;
const LENGTH = 160;
const draft = ref({ ...defaults });
const text = ref(sample);
const examples = computed(() =>
    text.value
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean),
);

const isText = computed(() => draft.value.task === "text");
const config = computed(() => ({
    ...draft.value,
    blocks: draft.value.blocks ? plan(draft.value) : null,
}));
const size = computed(() => {
    const words = new Set(examples.value.flatMap((line) => line.split(/\s+/u)));
    return estimate(draft.value, isText.value ? words.size : MODULUS);
});
const dirty = computed(
    () =>
        result !== undefined &&
        (!matches(config.value, result.config) ||
            (isText.value && examples.value.join("\n") !== result.examples.join("\n"))),
);
function invalid(line: string): boolean {
    return line.length > LENGTH || line.split(/\s+/u).length < 2;
}
const issue = computed(() => {
    if (!isText.value) {
        return draft.value.context < 2 ? "Для двух чисел нужен контекст от 2." : check(draft.value);
    }
    if (examples.value.length === 0 || examples.value.length > LIMIT) {
        return "Введите от 1 до 16 фраз.";
    }
    if (examples.value.some(invalid)) {
        return "В строке нужно хотя бы два слова и не больше 160 символов.";
    }
    return check(draft.value);
});
function build(): void {
    if (issue.value === "" && !status.disabled) {
        emit("request", {
            operation: "build",
            config: config.value,
            examples: isText.value ? examples.value : [],
        });
    }
}
function example(): void {
    text.value = sample;
}
function reset(): void {
    draft.value = { ...defaults };
    text.value = sample;
    build();
}
function restore(): void {
    const original = result?.config ?? defaults;
    draft.value = { ...original, blocks: original.blocks?.map((node) => ({ ...node })) ?? null };
    if (isText.value) {
        text.value = result?.examples.join("\n") ?? sample;
    }
}
watch(
    () => result,
    (model, previous) => {
        if (model && !previous) {
            restore();
        }
    },
    { immediate: true },
);
defineExpose({ reset });
</script>

<template>
    <section>
        <form @submit.prevent="build">
            <p v-if="!result">
                Для первого опыта оставьте настройки как есть и нажмите «Собрать модель». Обучаться
                будет маленькая модель, а не Qwen.
            </p>
            <label
                >Задача
                <select v-model="draft.task">
                    <option v-for="(name, task) in tasks" :key="task" :value="task">
                        {{ name }}
                    </option>
                </select>
            </label>
            <template v-if="isText">
                <div class="row between">
                    <h3>Учебные фразы</h3>
                    <button type="button" class="link" @click="example">Пример</button>
                </div>
                <label>
                    До 16 строк, слова через пробел
                    <textarea v-model="text" maxlength="1500" rows="4" spellcheck="false" />
                </label>
                <small
                    >Берём только последние слова перед ответом — сколько поместится в контекст.
                    Регистр и знаки важны.</small
                >
            </template>
            <p v-else>
                Два числа от 0 до 10 на входе. Ответ — остаток по модулю 11. Часть пар оставим для
                проверки обобщения.
            </p>
            <BuilderSettings v-model="draft" />
            <p v-if="!issue">
                По схеме: {{ fmt(size.count) }} параметров · {{ memory(size.bytes) }} весов.
            </p>
            <p v-if="issue" role="alert">{{ issue }}</p>
            <p v-else-if="dirty">Изменения ещё не применены. Справа остаётся прежняя модель.</p>
            <p v-else-if="result">Повторная сборка сбросит веса и историю.</p>
            <div class="row actions">
                <button
                    type="submit"
                    class="primary"
                    :aria-disabled="status.disabled || issue !== ''"
                >
                    {{ result ? "Собрать заново" : "Собрать модель" }}
                </button>
                <button v-if="dirty" type="button" @click="restore">Отменить правки</button>
            </div>
        </form>
    </section>
</template>

<style scoped>
.actions {
    margin-top: 14px;
}
select {
    width: 100%;
    min-height: 36px;
    color: var(--color-ink);
    background-color: var(--color-paper);
}
textarea {
    font-size: 16px;
    margin: 5px 0;
}
</style>
