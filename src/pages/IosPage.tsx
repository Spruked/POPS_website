import { Link } from 'react-router-dom';
import { ContentSection as Section, LaunchLinks, LaunchPage, StatusNote } from '../components/LaunchContent';

export default function IosPage() {
  return (
    <LaunchPage
      title="POPS for iPhone | Planned iOS Application"
      description="Learn how the planned POPS iPhone application fits with the Windows and Android products, what has been announced, and how to receive availability updates."
      path="/ios"
      eyebrow="iPhone application · Planned"
      heading="POPS for iPhone is planned for the next stage of the mobile family."
      intro="The iPhone edition is intended to make the same careful recordkeeping approach available on iOS. Development and release timing remain subject to readiness, testing, and approval."
    >
      <StatusNote>
        The founder has announced that iOS is expected to follow Android within a few weeks, subject to readiness. That is an expectation, not a guaranteed release date. No App Store listing, price, or cross-platform entitlement has been announced.
      </StatusNote>
      <Section id="ios-purpose" title="Why a mobile edition matters">
        <p>A parent may need to make a factual note soon after an exchange, preserve a source file, or review a chronology away from a desk. The planned iPhone application is intended to support that kind of mobile recordkeeping while remaining part of the broader POPS product family.</p>
        <p>The website does not represent a browser demonstration as an iPhone release. Mobile workflows, permissions, offline behavior, storage, recovery, and Windows transfer must be verified against the actual iOS build before they are described as available.</p>
      </Section>
      <Section id="ios-status" title="What is known and what is not">
        <dl className="launch-facts">
          <div><dt>Current status</dt><dd>Planned; no public App Store release is available from this website.</dd></div>
          <div><dt>Relationship to Android</dt><dd>Android is completing Google Play testing. iOS is a separate release track and should not be treated as available because Android testing is underway.</dd></div>
          <div><dt>Pricing and entitlement</dt><dd>No iOS price or cross-platform entitlement has been announced. Do not assume a Windows or Android purchase includes an iOS license until published terms say so.</dd></div>
          <div><dt>Release information</dt><dd>Availability, supported devices, permissions, privacy behavior, and transfer details will be published with a verified release.</dd></div>
        </dl>
      </Section>
      <Section id="ios-updates" title="How to follow the release">
        <p>Read the <Link to="/android">Android testing status</Link> for the current mobile work, or <Link to="/support">contact support</Link> with a general availability question. Please do not send private family records, court documents, or evidence through the website.</p>
        <div className="hero-actions"><Link className="btn btn-primary" to="/access">Review the current product family</Link><Link className="btn btn-ghost" to="/privacy">Read the privacy notice</Link></div>
      </Section>
      <LaunchLinks />
    </LaunchPage>
  );
}
