import { MotionConfig } from "framer-motion";
import { Hero } from "@/components/Hero";
import { Nav } from "@/components/Nav";
import { DemoTour } from "@/components/console/DemoTour";
import { ListenOverlay } from "@/components/console/ListenOverlay";
import { Console } from "@/components/sections/Console";
import { Dialects } from "@/components/sections/Dialects";
import { Footer } from "@/components/sections/Footer";
import { Pipeline } from "@/components/sections/Pipeline";
import { Results } from "@/components/sections/Results";
import { useAssistant } from "@/hooks/useAssistant";
import { useDemo } from "@/hooks/useDemo";
import { useTheme } from "@/hooks/useTheme";

export default function App() {
  const a = useAssistant();
  const demo = useDemo(a);
  const { theme, toggle } = useTheme();
  return (
    <MotionConfig reducedMotion="user">
      <a href="#assistant" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[100] focus:rounded-lg focus:bg-fg focus:px-4 focus:py-2 focus:text-ink-950">
        Skip to the assistant
      </a>
      <Nav a={a} theme={theme} toggle={toggle} />
      <main>
        <Hero />
        <Console a={a} demo={demo} />
        <Pipeline />
        <Dialects />
        <Results />
      </main>
      <Footer />
      <ListenOverlay a={a} />
      <DemoTour demo={demo} />
    </MotionConfig>
  );
}
