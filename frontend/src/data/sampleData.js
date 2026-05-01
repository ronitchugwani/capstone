const sampleData = {
  company: "Demo Corp",
  ts: 78.5,
  grade: "B",
  risk: "Low Risk",
  components: {
    C: 80,
    S: 70,
    V: 75,
    G: 64,
  },
  total_sentences: 148,
  principles_found: ["P1", "P3", "P4", "P6", "P8", "P9"],
  principle_distribution: {
    P1: 10,
    P3: 16,
    P4: 12,
    P6: 25,
    P8: 20,
    P9: 18,
  },
  flagged_sentences: [
    {
      sentence: "We aim to reduce emissions across our value chain.",
      reason: "Contains hedging phrase: aim to; no quantitative data found",
    },
    {
      sentence: "We are committed to sustainability across all operations.",
      reason: "Contains hedging phrase: committed to",
    },
    {
      sentence: "The company plans to improve renewable adoption in coming years.",
      reason: "Contains hedging phrase: plan to; no quantitative data found",
    },
    {
      sentence: "We intend to strengthen waste circularity programs.",
      reason: "Contains hedging phrase: intend to; no quantitative data found",
    },
  ],
  status: "success",
};

export default sampleData;
