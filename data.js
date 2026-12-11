// All content that changes lives here. Newest first. Edit by hand or let nieuws/dag.py write it.

// Episodes. youtube = the video id (the part after watch?v= in the YouTube link).
//   { date: "2026-12-14", title: "Claude Duet Keeps Working After You Close the App", youtube: "abc123XYZ00" },
window.EPISODES = [
];

// The most important AI news, kept up to date. One line per story; link to the original source.
window.NEWS = [
  { date: "2026-12-10", title: "Anthropic opens Claude Duet to paid subscribers in 153 countries", source: "Unite.AI", url: "https://www.unite.ai/anthropic-ends-claude-duet-research-preview-and-removes-waitlist/" },
  { date: "2026-12-10", title: "Meta reconstructs movies people watched from their brain scans", source: "OfficeChai", url: "https://officechai.com/ai/metas-brain-perception-decoder-reconstructs-movies-people-watched-from-their-fmri-scans-video-sound-and-dialogue-together/" },
  { date: "2026-12-10", title: "AI helps find hidden skin structures behind recurring eczema", source: "News-Medical", url: "https://www.news-medical.net/news/20261210/Scientists-discover-hidden-skin-structures-causing-recurring-eczema-flare-ups.aspx" },
  { date: "2026-12-09", title: "OpenAI tests a ChatGPT feature that makes phone calls for you", source: "9to5Mac", url: "https://9to5mac.com/2026/12/09/openai-is-testing-a-chatgpt-feature-for-people-who-avoid-phone-calls/" },
  { date: "2026-12-09", title: "MIT sensor uses AI to tell when someone takes an antidepressant", source: "MIT News", url: "https://news.mit.edu/2026/ai-sensor-can-tell-when-someone-takes-an-antidepressant-1209" }
];
window.NEWS_UPDATED = "2026-12-11";

// The leaderboards that matter.
// key = automatic data from bijwerken.py (auto.js): #1, rising and a chart, refreshed every day.
// Without key: leader / label / trending are filled in by hand ("" = just a link to the live ranking).
window.LEADERBOARDS = [
  { key: "hf", name: "Hugging Face Trending", what: "The open AI models people download and like most right now.", url: "https://huggingface.co/models?sort=trending" },
  { key: "eci", name: "Epoch Capabilities Index", what: "One overall score that combines many tests, from the independent research group Epoch AI.", url: "https://epoch.ai/benchmarks" },
  { key: "arc2", name: "ARC-AGI-2", what: "Puzzles that are easy for people and hard for AI.", url: "https://arcprize.org/leaderboard" },
  { key: "hle", name: "Humanity's Last Exam", what: "Very hard expert questions across many subjects.", url: "https://labs.scale.com/leaderboard/humanitys_last_exam" },
  { key: "swe", name: "SWE-bench Verified", what: "Can an AI fix real bugs in real software projects? Tested by Epoch AI.", url: "https://epoch.ai/benchmarks/swe-bench-verified" },
  { name: "Artificial Analysis", what: "Intelligence, speed and price of AI models side by side.", url: "https://artificialanalysis.ai/",
    leader: "Claude Fable 5.2 (Anthropic)", label: "", trending: "GPT-6.3 Astra (OpenAI): new, 1 point behind at a lower price" },
  { name: "Arena", what: "People compare AI models blind and vote for the better answer.", url: "https://arena.ai/leaderboard",
    leader: "Claude Fable 5.2 (Anthropic)", label: "#1 for agents", trending: "GPT-6.3 Astra (OpenAI): new #1 for building websites" }
];
window.LEADERBOARDS_UPDATED = "2026-12-11";
