"""Keyword subject classifier for judiciary MCQs, with neighbour smoothing
(papers are usually grouped subject by subject)."""
import re

S = {}  # subject -> list of (pattern, weight)


def add(subj, *pats, w=3):
    S.setdefault(subj, []).extend((re.compile(p, re.I), w) for p in pats)


add("Constitution of India", r"\barticles?\s*\d", r"constitution(al)?\b", r"fundamental (right|dut)", r"directive principles?", r"\bparliament\b", r"president of india|\bgovernor\b", r"\bwrit\b|mandamus|certiorari|habeas corpus|quo.?warranto", r"lok sabha|rajya sabha|speaker", r"\bamendment\b.*constitution|\d+(st|nd|rd|th) amendment", r"schedule.*constitution|seventh schedule|union list|state list|concurrent list", r"supreme court|high court.*article|basic structure|preamble|emergency|ordinance", r"election commission|comptroller|attorney general|advocate general|finance commission|panchayats?\b.*part ix|public service commission")
add("Criminal Law (IPC / BNS)", r"indian penal code|\bI\.?P\.?C\b|penal code|bharatiya nyaya sanhita|\bBNS\b", r"\bmurder|culpable homicide|\btheft\b|robbery|dacoity|extortion|cheating|criminal breach of trust|criminal misappropriation|defamation|kidnapping|abduction|\brape\b|grievous hurt|\bhurt\b|wrongful (restraint|confinement)|criminal (force|intimidation|trespass|conspiracy)|house.?(trespass|breaking)|abetment|\bassault\b|forgery|counterfeit|mischief|unlawful assembly|rioting|affray|private defen[cs]e|right of private|dowry death|sedition|mens rea|actus reus|common intention|common object|attempt to commit|unsoundness of mind|intoxication|general exceptions?|stolen property|receiving stolen", w=3)
add("Criminal Procedure (CrPC / BNSS)", r"criminal procedure|cr\.?\s?p\.?\s?c|code of criminal|bharatiya nagarik suraksha|\bBNSS\b", r"\bbail\b|anticipatory|cognizable|\bF\.?I\.?R\b|first information|charge.?sheet|police report|\bcognizance|summons case|warrant case|summary trial|plea bargaining|\bmagistrate|sessions? (court|judge|trial)|maintenance of wives|section 125|inquest|\bremand\b|compounding|compoundable|\bappeal\b.*conviction|revision|inherent powers?.*high court|section 482|proclaimed offender|police custody|judicial custody|discharge of accused|framing of charge|\bacquittal|executive magistrate|security for keeping the peace|public nuisance|section 144|section 164|section 161|section 156|section 200|section 313|section 436|section 437|section 438|section 439", w=2)
add("Evidence (IEA / BSA)", r"evidence act|indian evidence|bharatiya sakshya|\bBSA\b|\bevidence\b", r"\bconfession|dying declaration|admission|estoppel|burden of proof|presumption|res gestae|relevan(t|cy)|\bwitness|accomplice|hostile witness|leading question|examination.in.chief|cross.?examination|re.?examination|expert opinion|electronic record|secondary evidence|primary evidence|documentary evidence|oral evidence|privileged communication|character evidence|judicial notice|facts in issue|may presume|shall presume|conclusive proof|alibi|refresh(ing)? memory|competency of witness", w=2)
add("Civil Procedure Code", r"civil procedure|\bC\.?P\.?C\b|code of civil", r"\border\s+[IVXL]+\b|\border\s+\d+\s*,?\s*rule|\brule\s+\d+.*order|res judicata|res sub judice|sub.?judice|\bdecree|\bplaint|written statement|\bexecution\b|\bsuit\b|\bpleading|\binjunction|temporary injunction|interlocutory|\bcommission\b.*(local|issue)|\bcaveat|set.?off|counter.?claim|ex.?parte|\bsummons\b|garnishee|inter.?pleader|\bappeal from|second appeal|\breview\b|\breference\b|mesne profits|place of suing|jurisdiction of (civil )?court|indigent|pauper|minor.*next friend|representative suit|section 80|section 9\b|section 10\b|section 11\b|section 151", w=2)
add("Contract Act", r"contract act|indian contract|\bcontract\b", r"\boffer\b|acceptance|consideration|\bpromis(e|or|ee)|void agreement|voidable|free consent|coercion|undue influence|misrepresentation|\bfraud\b|quasi.?contract|novation|indemnity|guarantee|surety|bailment|bailee|bailor|\bpledge|pawn|\bagent\b|agency|principal and agent|wagering|restraint of trade|liquidated damages|breach of contract|frustration|impossibility|contingent contract|minor'?s? agreement|capacity to contract|competent to contract", w=2)
add("Specific Relief Act", r"specific relief|specific performance|rectification of instrument|rescission|cancellation of instrument|declaratory (decree|suit)|perpetual injunction|mandatory injunction|recovery of (specific )?(immovable|movable) property", w=4)
add("Transfer of Property Act", r"transfer of property|\bT\.?P\.?\s?Act\b|\bmortgage|\blease\b|\blessee|\blessor|\bgift\b|actionable claim|\bsale\b.*immovable|immovable property|lis pendens|part.?performance|doctrine of election|feeding the grant|ostensible owner|\bcharge\b.*immovable|redemption|foreclosure|subrogation|marshalling|contribution.*mortgage|usufructuary|exchange\b.*(property|ownership)|rule against perpetuity|vested interest|contingent interest|transfer to unborn", w=3)
add("Limitation Act", r"limitation act|period of limitation|limitation period|\blimitation\b|condonation of delay|sufficient cause.*delay|acknowledgment.*writing|section 5.*limitation|legal disability|continuous running of time|adverse possession", w=4)
add("Hindu Law", r"hindu|mitakshara|dayabhaga|coparcen|\bkarta\b|joint family|stridhan|sapinda|sagotra|hindu marriage|hindu succession|hindu adoption|hindu minority|saptapadi|judicial separation.*hindu|class.?i heir|dattak", w=4)
add("Muslim Law", r"muslim|mohammedan|muhammadan|\bmahr\b|\bdower\b|talaq|\biddat|khula|mubarat|\bhiba\b|\bwaqf|\bwakf|mutawalli|shia|sunni|hanafi|\bnikah|muta marriage|pre.?emption|shariat|\bqazi\b|marz.?ul.?maut|\bila\b|zihar|lian", w=4)
add("Law of Torts", r"\btorts?\b|tortious|negligence|nuisance|vicarious liability|strict liability|absolute liability|rylands|volenti|res ipsa|defamation.*(civil|tort)|malicious prosecution|false imprisonment|trespass to|contributory negligence|remoteness of damage|damnum sine injuria|injuria sine damno|consumer protection|motor vehicles?\s*act|deficiency in service", w=3)
add("Jurisprudence", r"jurisprudence|austin|kelsen|salmond|bentham|savigny|hart\b|dworkin|natural law|positivism|historical school|sociological school|realist|grundnorm|legal right|\bownership\b.*(concept|theory)|\bpossession\b.*(concept|theory|corpus|animus)|corporate personality|legal person|sources of law|precedent|ratio decidendi|obiter dicta|custom as a source|hohfeld|pound\b|roscoe", w=3)
add("International Law & Organisations", r"united nations|security council|general assembly|international court of justice|international criminal court|international law|\btreaty|convention on|geneva|vienna convention|world bank|world trade organi[sz]ation|international labour organi[sz]ation|world health organi[sz]ation|european union|commonwealth|human rights council|recognition of states|extradition|diplomatic|territorial sea|high seas|law of the sea|nationality|refugee", w=3)
add("Mercantile & Commercial Law", r"sale of goods|\bdirectors?\b|share ?holders?|memorandum of association|articles of association|winding up|negotiable instrument|cheque|promissory note|bill of exchange|holder in due course|dishonou?r of cheque|section 138|partnership|partner\b|limited liability partnership|companies act|\bcompany\b|insolvency|arbitration|conciliation|\bcaveat emptor|unpaid seller|condition and warranty|\bwarranty\b|commercial courts?", w=3)
add("Registration, Stamp & Court Fees", r"registration act|registrable|compulsorily registrable|stamp act|\bstamp duty|instrument.*stamp|court.?fees? act|\bcourt.?fee", w=4)
add("Special Criminal & Social Laws", r"\bN\.?D\.?P\.?S\b|narcotic|\bPOCSO|protection of children from sexual|juvenile justice|child in conflict|domestic violence|dowry prohibition|scheduled castes and the scheduled tribes|atrocities|arms act|prevention of corruption|information technology act|probation of offenders|immoral traffic|food (safety|adulteration)|essential commodities|prevention of money|\bPMLA|unlawful activities|\bUAPA|protection of women|sexual harassment|maintenance and welfare of parents|rights of persons with disabilities|pre.?conception|PC.?PNDT|medical termination of pregnancy|indecent representation|prohibition of child marriage|child marriage|bonded labour|untouchability|protection of civil rights|wildlife|environment protection|forest", w=4)
add("Interpretation of Statutes", r"interpretation of statutes|golden rule|mischief rule|literal rule|ejusdem generis|noscitur a sociis|expressio unius|harmonious construction|general clauses act|beneficial construction|purposive|casus omissus|reddendo singula", w=4)
add("Family & Succession (Other)", r"special marriage|indian succession|\bprobate\b|letters of administration|\bwill\b.*(testator|codicil|executor)|testator|codicil|guardians and wards|family courts?|christian|parsi|divorce act|indian divorce", w=4)
add("Administrative Law & Governance", r"administrative law|natural justice|audi alteram|nemo judex|delegated legislation|ombudsman|lokpal|lokayukta|right to information|\bRTI\b|tribunal|legal services authorit|lok adalat|central vigilance", w=3)
add("Legal Ethics & Advocates Act", r"advocates act|bar council|professional ethics|professional misconduct|contempt of court|legal profession", w=4)
add("Labour & Industrial Law", r"industrial disputes|workmen|trade union|factories act|minimum wages|payment of wages|employees'? (state insurance|compensation|provident)|gratuity|maternity benefit|labour", w=3)
add("UP Local Laws", r"u\.?\s?p\.?\s*(revenue code|zamindari|z\.?a\.?|municipalit|panchayat|urban buildings|consolidation of holdings|imposition of ceiling|urban planning|land revenue|kshettra|regulation of urban premises|gram)|uttar pradesh\s+(revenue|zamindari|municipal|panchayat|urban|consolidation|kshettra|regulation)|zamindari abolition|bhumidhar|asami|gaon sabha|gram sabha|nagar (palika|nigam)|consolidation officer|lekhpal|tahsildar|tehsildar|sirdar|bhumiswami", w=5)
add("Legal Maxims & Terminology", r"\bmaxim\b|legal (term|maxim|terminology)|latin|means\s*:?$|the term ['\"]", w=1)

NONLAW = [re.compile(p, re.I) for p in [
    r"synonym|antonym|one word substitut|idiom|phrase|spot the error|fill in the blank|choose the (correct|appropriate) (word|preposition|article)|plural|tense|passive voice|direct speech|indirect speech|meaning of the word|opposite of|spelling|grammatical",
    r"\briver\b|mountain|\bcapital of\b|national park|\bdance\b|\bfestival|olympic|cricket|football|hockey|\btemple\b|\bmonument|\bdynasty|mughal|maurya|gupta|battle of|freedom struggle|\bscientist\b|planet|vitamin|\bdisease\b|chemical|physics|\bcomputer\b|\bsoftware|hardware|\bCPU\b|\bRAM\b|internet|\bemail\b|keyboard|\bauthor of\b|\bwrote the book|nobel|award|\bpainter|\bsinger|\bpoet\b|census|\bGDP\b|inflation|budget|\bRBI\b|repo rate|\bfort\b|district of|largest|longest|highest|smallest",
]]
LOCAL_OTHER = re.compile(r"(?<![a-z])(madhya pradesh|m\.\s?p\.|chhattisgarh|c\.\s?g\.|rajasthan|punjab|haryana|delhi|maharashtra|bombay|bihar|jharkhand|uttarakhand|himachal|west bengal|odisha|orissa|gujarat|karnataka|kerala|tamil nadu|east punjab|andhra pradesh|a\.\s?p\.|telangana|assam|meghalaya|tripura|manipur|sikkim|mizoram|goa|jammu|kashmir|j\s?&\s?k|nagaland|arunachal|mysore|travancore|cochin|saurashtra)\b[^.?]{0,45}\b(act|code|rules?|regulations?|accommodation|land revenue|rent|court fees|stamp|excise|panchayat|municipal|tenancy|ceiling|control|police|abkari|cooperative|co-operative|village|survey|consolidation)\b", re.I)
LOCAL_GENERIC = re.compile(r"rent control|accommodation control|land revenue code|tenancy act|land reforms|ceiling on (agricultural )?land|panchayat raj act|municipal(ities)? act|municipal corporation act|excise act|police act", re.I)
LEGALWORD = re.compile(r"\b(act|section|sec\.|court|law|legal|suit|accused|offen[cs]e|right|contract|property|decree|appeal|judge|plaintiff|defendant|statute|article|constitution|petition|bail|evidence|witness|tribunal|jurisdiction|liability|code|rule|order|punish|crime|criminal|civil|marriage|succession|tenant|landlord|lease|mortgage|will|heir|guardian|minor|agreement|damages|compensation|injunction|writ|judgment|magistrate|police|arrest|trial|sentence|fine|imprisonment)\b", re.I)


ACRO = [(re.compile(r"\b(UNO?|ICJ|ICC|WTO|ILO|WHO|UNESCO|UNICEF|IMF|SAARC|ASEAN|BRICS|NATO|OPEC|UNHRC|UNCLOS|IAEA|G-?\d{1,2})\b"), "International Law & Organisations", 3)]
ACTS = [(re.compile(p, re.I), subj) for p, subj in [
    (r"indian penal code|\bI\.?P\.?C\b|bharatiya nyaya sanhita", "Criminal Law (IPC / BNS)"),
    (r"code of criminal procedure|criminal procedure code|cr\.?\s?p\.?\s?c|bharatiya nagarik suraksha", "Criminal Procedure (CrPC / BNSS)"),
    (r"evidence act|bharatiya sakshya", "Evidence (IEA / BSA)"),
    (r"code of civil procedure|civil procedure code|\bC\.?P\.?C\b", "Civil Procedure Code"),
    (r"contract act", "Contract Act"), (r"specific relief", "Specific Relief Act"),
    (r"transfer of property|\bT\.?\s?P\.?\s?Act", "Transfer of Property Act"), (r"limitation act", "Limitation Act"),
    (r"hindu (marriage|succession|adoption|minority)", "Hindu Law"), (r"constitution of india|\barticle\s*\d+", "Constitution of India"),
    (r"sale of goods|negotiable instruments?|partnership act|companies act|arbitration and conciliation", "Mercantile & Commercial Law"),
    (r"registration act|stamp act|court.?fees act", "Registration, Stamp & Court Fees"),
]]


def score(text):
    sc = {}
    for subj, pats in S.items():
        v = 0
        for p, w in pats:
            if p.search(text):
                v += w
        if v:
            sc[subj] = v
    for p, subj, w in ACRO:
        if p.search(text):
            sc[subj] = sc.get(subj, 0) + w
    for p, subj in ACTS:
        if p.search(text):
            sc[subj] = sc.get(subj, 0) + 6
    return sc


def classify_paper(qs, keep_all_law=False, state=None):
    """qs: list of dicts with stem/options. Adds 'subject' and 'excluded' (reason) in place."""
    texts = [q["stem"] + " " + " ".join(q.get("options", {}).values()) for q in qs]
    scores = [score(t) for t in texts]
    first = []
    for t, sc in zip(texts, scores):
        if sc:
            best = max(sc.items(), key=lambda kv: kv[1])
            first.append((best[0], best[1]))
        else:
            first.append((None, 0))
    n = len(qs)
    for i, q in enumerate(qs):
        subj, conf = first[i]
        t0 = texts[i]
        if keep_all_law and subj is None and (any(p.search(t0) for p in NONLAW) or not LEGALWORD.search(t0)):
            # UP law paper: current-affairs / international questions are kept under their own heading
            q["subject"] = "International Affairs & General (UP law paper)"
            continue
        # neighbour smoothing for weak / missing labels
        if conf < 3:
            neigh = [first[j][0] for j in range(max(0, i - 3), min(n, i + 4)) if j != i and first[j][1] >= 4]
            if neigh:
                top = max(sorted(set(neigh)), key=neigh.count)
                if neigh.count(top) >= 3 or (subj is None and neigh.count(top) >= 2):
                    subj = top
        excluded = ""
        t = texts[i]
        if not re.search(r"(?i)reorgani[sz]ation act", t) and (LOCAL_OTHER.search(t) or (state and state != "UP" and LOCAL_GENERIC.search(t))) and subj != "UP Local Laws" and not (state == "UP" and re.search(r"u\.?\s?p\.?|uttar pradesh", t, re.I)):
            excluded = "other-state local law"
        elif subj is None:
            run = sum(1 for j in range(max(0, i - 3), min(n, i + 4)) if j != i and first[j][0] is None)
            if keep_all_law:
                subj = "International Affairs & General (UP law paper)"
            elif any(p.search(t) for p in NONLAW) or run >= 3 or not LEGALWORD.search(t):
                excluded = "non-law (GK/English/other)"
            else:
                subj = "Miscellaneous Law"
        q["subject"] = subj or "Miscellaneous Law"
        if excluded:
            q["excluded"] = excluded
    return qs
