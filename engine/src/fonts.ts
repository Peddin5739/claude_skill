import {loadFont as loadBaloo2} from '@remotion/google-fonts/Baloo2';
import {loadFont as loadBalooTammudu2} from '@remotion/google-fonts/BalooTammudu2';
import {loadFont as loadBalooThambi2} from '@remotion/google-fonts/BalooThambi2';
import {loadFont as loadCaveat} from '@remotion/google-fonts/Caveat';
import {Lang} from './types';

const weights: ('600' | '700' | '800')[] = ['600', '700', '800'];

const baloo2 = loadBaloo2('normal', {weights, subsets: ['latin', 'devanagari']}).fontFamily;
const tammudu = loadBalooTammudu2('normal', {weights, subsets: ['latin', 'telugu']}).fontFamily;
const thambi = loadBalooThambi2('normal', {weights, subsets: ['latin', 'tamil']}).fontFamily;

/** handwriting for on-screen notes (Latin only; other scripts fall back to their normal font) */
export const noteFont = loadCaveat('normal', {weights: ['700'], subsets: ['latin']}).fontFamily;

export const fontFor = (lang: Lang): string => {
	if (lang === 'te') return `${tammudu}, ${baloo2}, sans-serif`;
	if (lang === 'ta') return `${thambi}, ${baloo2}, sans-serif`;
	return `${baloo2}, sans-serif`;
};

/** Indic scripts have tall ascenders/descenders; scale them down slightly. */
export const fontScale = (lang: Lang): number => (lang === 'en' ? 1 : 0.9);
