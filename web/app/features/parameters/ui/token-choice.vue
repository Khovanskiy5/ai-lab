<script setup lang="ts">
const selected = defineModel<number>({ required: true });
defineProps<{
    /** Подпись выбранной точки. */
    title: string;
    /** Фрагменты исходной последовательности. */
    tokens: string[];
}>();
</script>
<template>
    <label
        >{{ title }}
        <select v-model="selected">
            <option v-for="(token, i) in tokens" :key="i" :value="i">
                {{ `${i + 1} · ${token}` }}
            </option>
        </select>
    </label>
</template>
