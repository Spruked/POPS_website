import { Link } from "react-router-dom";
import { ContentSection as Section, LaunchLinks, LaunchPage, StatusNote } from "../components/LaunchContent";

export default function DesktopAppPage() {
  return (
    <LaunchPage
      title="POPS Desktop for Windows | $99 Desktop Application"
      description="Understand POPS Desktop for Windows: the published $99 one-time offer, recordkeeping workflow, local-first boundaries, Android relationship, and release requirements."
      path="/desktop-app"
      eyebrow="POPS Desktop · Windows Desktop"
      heading="We’re Proud to Introduce P.O.P.S. for Windows."
      intro="We built P.O.P.S. for Windows to give parents a practical place for their important records. Bring dated notes, supporting material, and a chronological history together in one workspace, ready for your own review and informed conversations with counsel."
    >
      <StatusNote>
        Explore the guided demonstration now. Official Windows download and purchase options will follow the verified release.
      </StatusNote>

      <Section id="windows-benefits" title="Bring Every Important Detail Together">
        <div className="launch-grid">
          <article className="launch-card">
            <h3>Record involvement</h3>
            <p>Organize dated events and notes into a chronology you can return to and review.</p>
          </article>
          <article className="launch-card">
            <h3>Connect supporting material</h3>
            <p>Keep relevant files associated with an event and preserve context about what you recorded.</p>
          </article>
          <article className="launch-card">
            <h3>Prepare for review</h3>
            <p>Use an organized history as a starting point for personal review or discussion with counsel.</p>
          </article>
        </div>
        <p>POPS brings your records into a clearer history for personal review and conversations with counsel. It supports factual organization rather than making legal determinations. Available workflows are described in each release, and a website demonstration must not be treated as proof that a feature is present in the installed application.</p>
        <Link to="/how-you-use-it">Explore a five-step demonstration</Link>
      </Section>

      <Section id="windows-offer" title="Discover the Windows Offer">
        <div className="launch-card">
          <div className="launch-price">$99.00 one time</div>
          <p>POPS Desktop Access is the published $99 one-time Windows application license with lifetime POPS Membership included. Android access is included after Google Play testing is complete. Membership alone is not an application license, and POPS Desktop buyers should not add membership separately.</p>
          <p>Purchasing will open with verified installation, activation, licensing, and refund information. You can explore the application and save the published offer for reference in the meantime.</p>
          <div className="hero-actions">
            <Link className="btn btn-primary" to="/access">Review access options</Link>
            <Link className="btn btn-ghost" to="/faq">Read buying FAQs</Link>
          </div>
        </div>
      </Section>

      <Section id="windows-privacy" title="Private records, in your control">
        <p>Your personal case documentation belongs in your local POPS workspace, separate from website accounts and general forms.</p>
        <p>See the release notes for supported security, backup, and recovery features.</p>
        <div className="hero-actions">
          <Link className="btn btn-ghost" to="/privacy">Read the privacy notice</Link>
          <Link className="btn btn-ghost" to="/installation">Installation preparation</Link>
        </div>
      </Section>

      <Section id="other-platforms" title="Other POPS platforms">
        <p>We’re excited to announce the Android app is finished and completing Google Play testing. Android will be included with your POPS desktop purchase when testing is complete. An iPhone edition is planned on a separate release track.</p>
        <Link to="/android">See Android testing status</Link> <Link to="/ios">Read the iOS plan</Link>
      </Section>
      <LaunchLinks />
    </LaunchPage>
  );
}
