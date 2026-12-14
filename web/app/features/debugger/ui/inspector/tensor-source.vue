<script setup lang="ts">
const head = defineModel<number>("head", { required: true });
const position = defineModel<number>("position", { required: true });
defineProps<{
    /** Количество голов внимания в модели. */
    heads: number;
    /** Входные токены в порядке следования. */
    tokens: string[];
}>();
</script>
<template>
    <div class="row options">
        <label
            >Голова
            <select v-model="head">
                <option v-for="i in heads" :key="i" :value="i">{{ i }}</option>
            </select></label
        >
        <label
            >Источник K и V
            <select v-model="position">
                <option v-for="(token, i) in tokens" :key="i" :value="i">
                    {{ `${i + 1} · ${token}` }}
                </option>
            </select></label
        >
    </div>
</template>
<style scoped>
.options {
    margin-block: 0.75rem;
}
select {
    max-inline-size: 100%;
}
</style>
