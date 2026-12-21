import { QueryClientProvider } from "@tanstack/react-query";
import { queryClient } from "./api";
import { MenuPage } from "./pages/Menu";

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <MenuPage />
    </QueryClientProvider>
  );
}
