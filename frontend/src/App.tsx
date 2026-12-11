import { Suspense } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Home from './pages/Home';
import { NotFound } from './pages/NotFound';
import { UnderConstruction } from './pages/UnderConstruction';
import { RouteErrorBoundary } from '@webbpulse/app-shell/react-router';
import { renderErrorFallback, reportRenderError } from './components/common';
import {
  BlogListPage,
  BlogPostPage,
  CaseStudyPage,
  PrivacyPage,
} from './routing/pages';
import './styles/globals.css';

const UNDER_CONSTRUCTION = false;

/**
 * The route table, or the holding page when the site is switched off. Shared
 * by the browser router and the build-time prerender.
 *
 * @returns The routes element, or the holding page.
 */
export function AppRoutes() {
  return (
    <RouteErrorBoundary
      fallback={renderErrorFallback}
      onError={reportRenderError}
    >
      <Suspense fallback={null}>
        <Routes>
          {UNDER_CONSTRUCTION ? (
            <>
              <Route path="/" element={<UnderConstruction />} />
              <Route path="/blog" element={<UnderConstruction />} />
              <Route path="/blog/:slug" element={<UnderConstruction />} />
            </>
          ) : (
            <>
              <Route path="/" element={<Home />} />
              <Route path="/blog" element={<BlogListPage />} />
              <Route path="/blog/:slug" element={<BlogPostPage />} />
              <Route path="/work/:slug" element={<CaseStudyPage />} />
            </>
          )}
          <Route path="/privacy" element={<PrivacyPage />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </RouteErrorBoundary>
  );
}

/**
 * The application in the browser router.
 *
 * @returns The routes wrapped in a browser router.
 */
function App() {
  return (
    <Router>
      <AppRoutes />
    </Router>
  );
}

export default App;
