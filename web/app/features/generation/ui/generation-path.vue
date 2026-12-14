<script setup lang="ts">
import { computed } from "vue";

import type { Branch, Result } from "../model/generation";

const { node } = defineProps<{
    /** Текущая ветвь. */ node: Result;
    /** Добавленные токены. */ suffix: string[];
    /** Сохранённые продолжения. */ leaves: Branch[];
    /** Переходы временно недоступны. */ blocked: boolean;
}>();
const emit = defineEmits<{ inspect: [path: number[]] }>();
const path = computed(() => node.path);
function back(): void {
    emit("inspect", path.value.slice(0, -1));
}
</script>

<template>
    <p class="output">{{ node.text }}</p>
    <div class="row">
        <b>Путь · {{ path.length }}/32</b>
        <button type="button" :disabled="blocked || !path.length" @click="back">Назад</button>
        <button
            v-for="(token, i) in suffix"
            :key="i"
            type="button"
            :disabled="blocked || i + 1 === path.length"
            :aria-label="`К шагу ${i + 1}: ${token}`"
            @click="() => emit('inspect', path.slice(0, i + 1))"
        >
            {{ token }}
        </button>
    </div>
    <details v-if="leaves.length">
        <summary>Сохранённые ветви · {{ leaves.length }} из 24</summary>
        <div class="row">
            <button
                v-for="leaf in leaves"
                :key="leaf.path.join()"
                type="button"
                :disabled="blocked"
                :aria-pressed="leaf.path.join() === path.join()"
                @click="() => emit('inspect', leaf.path)"
            >
                {{ leaf.tokens.join(" › ") }}
            </button>
        </div>
    </details>
</template>

<style scoped>
.output {
    white-space: pre-wrap;
    font-size: 18px;
    color: var(--color-ink);
}
</style>
