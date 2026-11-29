import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { LaunchPage, ContentSection as Section, StatusNote } from '../components/LaunchContent';
import { CustomerField, FormFeedback, Honeypot } from '../components/CustomerForms';
import { CustomerError, customerPost } from '../services/customerApi';
import { trackTikTokBetaPageView, trackTikTokBetaFormAttempt, trackTikTokBetaSignup } from '../services/tiktokPixel';

const sources = ['tiktok', 'facebook', 'instagram', 'youtube', 'friend', 'other'] as const;

export default function BetaSignupPage() {
  const [params] = useSearchParams();
  const trackingSource = params.get('utm_source')?.toLowerCase() ?? '';
  const initialSource = sources.find(source => source === trackingSource) ?? '';
  const [source, setSource] = useState<string>(initialSource);
  useEffect(() => { trackTikTokBetaPageView(); }, []);
  const [busy, setBusy] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [message, setMessage] = useState('');
  const [failed, setFailed] = useState(false);
  const [errors, setErrors] = useState<Record<string, string[]>>({});

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    trackTikTokBetaFormAttempt();
    setBusy(true);
    setFailed(false);
    setMessage('');
    setErrors({});
    const payload = Object.fromEntries(new FormData(event.currentTarget));
    try {
      const result = await customerPost<{message: string; created?: boolean}>('beta', {
        ...payload, source, consent: payload.consent === 'on',
        updates: false, platform: payload.platform || 'android',
        experience: 'new',
      });
      setMessage(result.message);
      if (result.created === true) trackTikTokBetaSignup();
      setSubmitted(true);
    } catch (error) {
      setFailed(true);
      setMessage(error instanceof Error ? error.message : 'Could not save your registration.');
      if (error instanceof CustomerError) setErrors(error.fields);
    } finally {
      setBusy(false);
    }
  }

  return <LaunchPage
    title="POPS Android Testing Offer | 20 Complimentary Places"
    description="Express interest in one of twenty complimentary POPS Android testing places, including complimentary Windows desktop access for selected participants who test and provide meaningful feedback."
    path="/beta-signup"
    eyebrow="POPS • Twenty-person Android testing offer"
    heading="Help us test the Android application."
    intro="We are inviting interested mothers and fathers to express interest in a limited twenty-person Android testing offer. Selected participants receive complimentary Android access and complimentary Windows desktop access in return for testing the application and providing meaningful feedback."
  >
    <StatusNote>There are twenty places in this specific offer. Applying does not guarantee acceptance, create a license, or promise a release date. We will contact selected testers with the build, instructions, known limitations, and participation terms.</StatusNote>
    <Section id="beta-offer" title="What this offer includes">
      <ul><li>Complimentary access to the Android application for selected testers.</li><li>Complimentary access to the Windows desktop application for the selected testers.</li><li>A clear expectation that participants test the supplied application and provide useful feedback.</li></ul>
      <p>This offer is separate from general beta interest and the first-100 paid-customer program. It does not require a purchase, does not award a first-100 position, and does not create a right to future upgrades or additional platform licenses.</p>
    </Section>
    <Section id="beta-signup" title="Register your interest">
      <p>Registration is an expression of interest, not a guaranteed invitation. Please do not submit any private family records, court documents, or information about children.</p>
      <p>Questions about testing? Email <a href="mailto:betatesters@popsproof.com">betatesters@popsproof.com</a>. The registration form below is the way to express interest. Please provide only contact and general platform information; never send family evidence, court documents, private messages, or child information.</p>
      <form className="launch-form" onSubmit={submit} aria-busy={busy}>
        <CustomerField name="name" label="Full name" autoComplete="name" maxLength={100} required errors={errors} />
        <CustomerField name="email" label="Email address" type="email" autoComplete="email" required errors={errors} />
        <CustomerField name="phone" label="Phone number" type="tel" autoComplete="tel" maxLength={30} required errors={errors} />
        <CustomerField name="street_address" label="Street address (optional)" autoComplete="street-address" maxLength={200} errors={errors} />
        <CustomerField name="city" label="City (optional)" autoComplete="address-level2" maxLength={100} errors={errors} />
        <CustomerField name="state" label="State (optional)" autoComplete="address-level1" maxLength={100} errors={errors} />
        <label htmlFor="beta-signup-platform">Device you can test</label>
        <select id="beta-signup-platform" name="platform" defaultValue="android" required>
          <option value="android">Android phone</option>
          <option value="windows">Windows computer</option>
          <option value="both">Both Android and Windows</option>
        </select>
        <label htmlFor="beta-signup-source">Where did you hear about POPS?</label>
        <select id="beta-signup-source" value={source} onChange={event => setSource(event.target.value)} required>
          <option value="">Select one</option>
          <option value="tiktok">TikTok</option>
          <option value="facebook">Facebook</option>
          <option value="instagram">Instagram</option>
          <option value="youtube">YouTube</option>
          <option value="friend">Friend or family</option>
          <option value="other">Other</option>
        </select>
        <Honeypot />
        <label className="launch-check"><input type="checkbox" name="consent" required /><span>I agree to be contacted regarding POPS beta testing and have read the <Link to="/privacy">Privacy Notice</Link>. My information is for beta registration, not an unrelated marketing subscription.</span></label>
        <FormFeedback message={message} error={failed} />
        <button className="btn btn-primary" type="submit" disabled={busy || submitted}>{busy ? 'Submitting…' : submitted ? 'Registration received' : 'Join the beta interest list'}</button>
      </form>
    </Section>
  </LaunchPage>;
}
