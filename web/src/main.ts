import '@fontsource-variable/instrument-sans/wdth.css';
import './styles/tokens.css';
import './styles/base.css';
import { mount } from 'svelte';
import App from './App.svelte';
import { initTheme } from './lib/stores/theme';

initTheme();

const target = document.getElementById('app');
if (!target) throw new Error('#app fehlt');

export default mount(App, { target });
