import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {fontFor, fontScale} from './fonts';
import {CaptionPosition, Format, Lang, Word} from './types';

const BREAK = /[.!?,;:।॥]$/;

const chunk = (words: Word[], maxWords: number, maxChars: number, brk = BREAK): Word[][] => {
	const out: Word[][] = [];
	let cur: Word[] = [];
	for (const w of words) {
		const len = cur.reduce((n, x) => n + x.text.length + 1, 0);
		if (cur.length && (cur.length >= maxWords || len + w.text.length > maxChars)) {
			out.push(cur);
			cur = [];
		}
		cur.push(w);
		if (brk.test(w.text)) {
			out.push(cur);
			cur = [];
		}
	}
	if (cur.length) out.push(cur);
	return out;
};

/** Karaoke captions. Rendered inside a <Sequence> that starts with the narration audio. */
export const Captions: React.FC<{
	words: Word[];
	lang: Lang;
	format: Format;
	accent: string;
	position: CaptionPosition;
	look?: 'bright';
}> = ({words, lang, format, accent, position, look}) => {
	const frame = useCurrentFrame();
	const {fps, width} = useVideoConfig();
	const t = frame / fps;
	const portrait = format === 'portrait';
	// songs: one full lyric line at a time (a line's last word ends with "\n" in the timing file)
	const groups = look === 'bright' ? chunk(words, 12, 70, /\n$/) : chunk(words, portrait ? 4 : 7, portrait ? 24 : 44);
	if (!groups.length) return null;

	let gi = groups.findIndex((g, i) => {
		const next = groups[i + 1];
		return t >= g[0].start - 0.08 && (!next || t < next[0].start - 0.08);
	});
	if (gi === -1) {
		if (t < groups[0][0].start) return null;
		gi = groups.length - 1;
	}
	const group = groups[gi];
	if (t > group[group.length - 1].end + 0.6) return null;

	const groupStartFrame = Math.round((group[0].start - 0.08) * fps);
	const pop = spring({frame: frame - groupStartFrame, fps, config: {damping: 12, stiffness: 180}});
	const size = (portrait ? width * 0.066 : width * 0.034) * fontScale(lang);

	const placement: React.CSSProperties =
		position === 'top'
			? {justifyContent: 'flex-start', paddingTop: portrait ? '16%' : '5%'}
			: position === 'middle'
				? {justifyContent: 'center'}
				: {justifyContent: 'flex-end', paddingBottom: portrait ? '30%' : '7%'};

	return (
		<AbsoluteFill style={{alignItems: 'center', ...placement}}>
			<div
				style={{
					transform: `scale(${0.8 + 0.2 * pop})`,
					opacity: pop,
					maxWidth: portrait ? '86%' : look === 'bright' ? '94%' : '75%',
					textAlign: 'center',
					fontFamily: fontFor(lang),
					fontWeight: 800,
					fontSize: size,
					lineHeight: 1.35,
					padding: `${size * 0.12}px ${size * 0.35}px`,
					borderRadius: size * 0.3,
					backgroundColor: look === 'bright' ? 'rgba(74,52,120,0.62)' : 'rgba(0,0,0,0.38)',
				}}
			>
				{group.map((w, i) => {
					const active = t >= w.start && t < w.end + 0.05;
					const spoken = t >= w.start;
					return (
						<span
							key={i}
							style={{
								display: 'inline-block',
								margin: `0 ${size * 0.22}px`,
								color: active ? accent : spoken ? '#fff' : 'rgba(255,255,255,0.82)',
								transform: active ? 'scale(1.05) translateY(-2px)' : 'none',
								textShadow: '0 0 6px rgba(0,0,0,.95), 0 3px 3px rgba(0,0,0,.8)',
							}}
						>
							{w.text.trim()}
						</span>
					);
				})}
			</div>
		</AbsoluteFill>
	);
};
