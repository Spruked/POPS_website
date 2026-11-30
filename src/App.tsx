import NotedAttorneysPage from "./pages/noted_attorneys_page";
import { BrowserRouter, Navigate, Routes, Route } from "react-router-dom";
import Analytics from "./components/Analytics";
import Layout from "./components/Layout";
import LandingSplash from "./components/LandingSplash";
import HomePage from "./pages/HomePage";
import StateVisitationEstimatesPage from "./pages/StateVisitationEstimatesPage";
import FatherAbsenceStatisticsPage from "./pages/FatherAbsenceStatisticsPage";
import ChildSupportLedgerPage from "./pages/ChildSupportLedgerPage";
import AboutPage from "./pages/AboutPage";
import DownloadPage from "./pages/DownloadPage";
import CartPage from "./pages/CartPage";
import CheckoutPage from "./pages/CheckoutPage";
import CounselHandoffPage from "./pages/CounselHandoffPage";
import MissouriFormsPage from "./pages/MissouriFormsPage";
import EventsPage from "./pages/EventsPage";
import AccountPortalPage from "./pages/AccountPortalPage";
import DeclarationPage from "./pages/DeclarationPage";
import LexiconPage from "./pages/LexiconPage";
import PledgePage from "./pages/PledgePage";
import TermsPage from "./pages/TermsPage";
import PoliciesProceduresPage from "./pages/PoliciesProceduresPage";
import PrivacyPage from "./pages/PrivacyPage";
import WebsiteFloatingOrb from "./orb/WebsiteFloatingOrb";
import SeePopsInActionPage from "./pages/SeePopsInActionPage";
import ProductDemoPage from "./pages/ProductDemoPage";
import DesktopAppPage from "./pages/DesktopAppPage";
import HowYouUseItPage from "./pages/HowYouUseItPage";
import { AndroidPage, EarlyAdoptersPage, InstallationPage, FaqPage, NotFoundPage } from "./pages/LaunchPages";
import { BetaPage, SupportPage } from "./pages/ParticipationPages";
import BetaSignupPage from "./pages/BetaSignupPage";
import { MissouriCustodyPage, MissouriParentagePage } from "./pages/MissouriFamilyLawPages";
import IosPage from "./pages/IosPage";

function App() {
  return (
    <BrowserRouter>
      <Analytics />
      <LandingSplash />
      <Layout>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/pricing" element={<Navigate to="/access" replace />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/see-pops-in-action" element={<SeePopsInActionPage />} />
          <Route path="/product-demo" element={<ProductDemoPage />} />
          <Route path="/desktop-app" element={<DesktopAppPage />} />
          <Route path="/android" element={<AndroidPage />} />
          <Route path="/ios" element={<IosPage />} />
          <Route path="/beta" element={<BetaPage />} />
          <Route path="/beta-signup" element={<BetaSignupPage />} />
          <Route path="/early-adopters" element={<EarlyAdoptersPage />} />
          <Route path="/installation" element={<InstallationPage />} />
          <Route path="/faq" element={<FaqPage />} />
          <Route path="/support" element={<SupportPage />} />
          <Route path="/contact" element={<Navigate to="/support" replace />} />
          <Route path="/how-you-use-it" element={<HowYouUseItPage />} />
          <Route path="/missouri-fathers-rights" element={<MissouriCustodyPage />} />
          <Route path="/missouri-fathers-rights/paternity-enforcement" element={<MissouriParentagePage />} />
          <Route path="/access" element={<DownloadPage />} />
          <Route path="/download" element={<Navigate to="/access" replace />} />
          <Route path="/cart" element={<CartPage />} />
          <Route path="/checkout" element={<CheckoutPage />} />
          <Route path="/attorney-referral" element={<Navigate to="/noted-counsel" replace />} />
          <Route path="/noted-counsel" element={<NotedAttorneysPage />} />
          <Route path="/counsel-handoff" element={<CounselHandoffPage />} />
          <Route path="/missouri-forms" element={<MissouriFormsPage />} />
          <Route path="/events" element={<EventsPage />} />
          <Route path="/account" element={<AccountPortalPage />} />
          <Route path="/account/verify" element={<AccountPortalPage />} />
          <Route path="/account/reset" element={<AccountPortalPage />} />
          <Route path="/account/profile" element={<AccountPortalPage />} />
          <Route path="/account/preferences" element={<AccountPortalPage />} />
          <Route path="/account/admin" element={<AccountPortalPage />} />
          <Route path="/account/email/verify" element={<AccountPortalPage />} />
          <Route path="/declaration" element={<DeclarationPage />} />
          <Route path="/pledge" element={<PledgePage />} />
          <Route path="/lexicon" element={<LexiconPage />} />
          <Route path="/lexicon/:slug" element={<LexiconPage />} />
          <Route path="/terms" element={<TermsPage />} />
          <Route path="/policies-procedures" element={<PoliciesProceduresPage />} />
          <Route path="/privacy" element={<PrivacyPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

export default App;
