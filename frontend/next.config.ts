import type { NextConfig } from "next";

// `next dev` her açılışta AGENTS.md üretmesin.
const ayar: NextConfig = {
  agentRules: false,
  experimental: { agentUpgrade: false },
};

export default ayar;
