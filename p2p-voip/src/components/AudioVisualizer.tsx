'use client';

export default function AudioVisualizer({ active }: { active: boolean }) {
  if (!active) return null;

  return (
    <div className="flex items-center justify-center gap-1 h-8">
      {[...Array(5)].map((_, i) => (
        <div
          key={i}
          className="w-1 bg-stone-400 rounded-full audio-bar"
          style={{
            height: '4px',
            animationDelay: `${i * 0.1}s`,
          }}
        />
      ))}
    </div>
  );
}
