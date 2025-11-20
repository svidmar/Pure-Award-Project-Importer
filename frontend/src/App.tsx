import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ExcelImport } from './components/ExcelImport';

const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-gray-100">
        {/* AAU Header */}
        <header className="bg-[#211A52] shadow-lg">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-bold text-white flex items-center gap-2">
                  Pure Award & Project Importer
                  <span className="text-xs font-semibold bg-[#F9C939] text-[#211A52] px-2 py-0.5 rounded-full">
                    BETA
                  </span>
                </h1>
                <p className="mt-1 text-sm text-gray-300">
                  Bulk import awards and projects into Pure from Excel
                </p>
              </div>
              <div className="text-[#F9C939] font-semibold text-sm">
                Aalborg University
              </div>
            </div>
          </div>
        </header>

        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <ExcelImport />
        </main>

        <footer className="bg-[#211A52] border-t-4 border-[#F9C939]">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
            <p className="text-center text-sm text-gray-300">
              Pure Award & Project Importer v2.1.0 | Developed for Aalborg University
            </p>
          </div>
        </footer>
      </div>
    </QueryClientProvider>
  );
}

export default App;
