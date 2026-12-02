export interface SamplePhrase {
  label: string;
  text: string;
}

export const SAMPLE_PHRASES: SamplePhrase[] = [
  {
    label: "Greeting",
    text: "សួស្តី! តើអ្នកសុខសប្បាយទេ?",
  },
  {
    label: "Khmer language",
    text: "ភាសាខ្មែរគឺជាភាសាដ៏ស្រស់ស្អាតមួយ។",
  },
  {
    label: "Cambodia",
    text: "ខ្ញុំស្រឡាញ់ប្រទេសកម្ពុជា និងវប្បធម៌ខ្មែរ។",
  },
  {
    label: "Thank you",
    text: "សូមអរគុណច្រើនសម្រាប់ការជួយរបស់អ្នក។",
  },
  {
    label: "Meme",
    text: "ម៉ែអើយ! កូនឃ្លានបាយហើយ!",
  },
];

export interface PresetDefinition {
  id: string;
  speed: number;
  pitch: number;
  volume: number;
  fallbackLabel: string;
}

export const PRESET_ORDER = [
  "natural",
  "meme",
  "high",
  "deep",
  "robot",
  "fast",
  "slow",
] as const;

export const PRESET_DEFAULTS: Record<string, PresetDefinition> = {
  natural: {
    id: "natural",
    speed: 1,
    pitch: 1,
    volume: 1,
    fallbackLabel: "Natural",
  },
  meme: {
    id: "meme",
    speed: 1.15,
    pitch: 1.25,
    volume: 1,
    fallbackLabel: "Meme Voice",
  },
  high: {
    id: "high",
    speed: 1.05,
    pitch: 1.3,
    volume: 1,
    fallbackLabel: "High-pitched",
  },
  deep: {
    id: "deep",
    speed: 0.95,
    pitch: 0.75,
    volume: 1.05,
    fallbackLabel: "Deep",
  },
  robot: {
    id: "robot",
    speed: 1,
    pitch: 0.95,
    volume: 1,
    fallbackLabel: "Robot",
  },
  fast: {
    id: "fast",
    speed: 1.5,
    pitch: 1,
    volume: 1,
    fallbackLabel: "Fast",
  },
  slow: {
    id: "slow",
    speed: 0.7,
    pitch: 0.95,
    volume: 1,
    fallbackLabel: "Slow",
  },
};
