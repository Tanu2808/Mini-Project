package com.careerguide;

import com.careerguide.entity.*;
import com.careerguide.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.boot.CommandLineRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;

@Component
@RequiredArgsConstructor
public class DataLoader implements CommandLineRunner {

    private final SkillRepository skillRepository;
    private final JobRepository jobRepository;
    private final CareerPathRepository careerPathRepository;
    private final UserRepository userRepository;
    private final UserSkillRepository userSkillRepository;
    private final CourseRepository courseRepository;
    private final PasswordEncoder passwordEncoder;

    @Override
    public void run(String... args) {
        if (jobRepository.count() > 0) return; // Already seeded

        System.out.println("🌱 Seeding database...");
        seedSkills();
        seedJobs();
        seedCareerPaths();
        seedCourses();
        seedTestUser();
        System.out.println("✅ Database seeded successfully!");
    }

    private void seedSkills() {
        String[][] skills = {
            // IT
            {"Python", "Programming Language", "Information Technology"},
            {"Java", "Programming Language", "Information Technology"},
            {"Spring Boot", "Framework", "Information Technology"},
            {"React", "Framework", "Information Technology"},
            {"Node.js", "Runtime", "Information Technology"},
            {"SQL", "Database", "Information Technology"},
            {"Docker", "DevOps", "Information Technology"},
            {"Kubernetes", "DevOps", "Information Technology"},
            {"REST APIs", "Architecture", "Information Technology"},
            {"Git", "Version Control", "Information Technology"},
            {"Machine Learning", "AI/ML", "Information Technology"},
            {"Deep Learning", "AI/ML", "Information Technology"},
            {"NLP", "AI/ML", "Information Technology"},
            {"Cloud AWS", "Cloud", "Information Technology"},
            {"Cloud Azure", "Cloud", "Information Technology"},
            {"System Design", "Architecture", "Information Technology"},
            {"Microservices", "Architecture", "Information Technology"},
            {"DevOps", "DevOps", "Information Technology"},
            {"CI/CD", "DevOps", "Information Technology"},
            {"JavaScript", "Programming Language", "Information Technology"},
            {"TypeScript", "Programming Language", "Information Technology"},
            {"MongoDB", "Database", "Information Technology"},
            {"Redis", "Database", "Information Technology"},
            {"Linux", "Operating System", "Information Technology"},
            {"Cybersecurity", "Security", "Information Technology"},
            // Business
            {"Financial Analysis", "Finance", "Business & Finance"},
            {"Excel", "Productivity", "Business & Finance"},
            {"Power BI", "Analytics", "Business & Finance"},
            {"Project Management", "Management", "Business & Finance"},
            {"Agile", "Methodology", "Business & Finance"},
            {"Scrum", "Methodology", "Business & Finance"},
            {"Business Strategy", "Strategy", "Business & Finance"},
            {"Data Analysis", "Analytics", "Business & Finance"},
            {"Accounting", "Finance", "Business & Finance"},
            {"Risk Management", "Finance", "Business & Finance"},
            // Healthcare
            {"Clinical Research", "Research", "Healthcare"},
            {"Medical Coding", "Informatics", "Healthcare"},
            {"Healthcare IT", "Technology", "Healthcare"},
            {"Patient Care", "Clinical", "Healthcare"},
            {"Pharmacology", "Medicine", "Healthcare"},
            {"Epidemiology", "Research", "Healthcare"},
            {"Medical Imaging", "Diagnostics", "Healthcare"},
            {"Health Informatics", "Informatics", "Healthcare"},
            {"Medical Writing", "Communication", "Healthcare"},
            // Design
            {"Figma", "Tool", "Design"},
            {"Adobe XD", "Tool", "Design"},
            {"UI/UX Design", "Design", "Design"},
            {"Graphic Design", "Design", "Design"},
            {"Prototyping", "Design", "Design"},
            {"User Research", "Research", "Design"},
            {"Wireframing", "Design", "Design"},
            {"Adobe Illustrator", "Tool", "Design"},
            {"Motion Design", "Design", "Design"},
            // Data Science
            {"R", "Programming Language", "Data Science"},
            {"Statistics", "Mathematics", "Data Science"},
            {"Data Visualization", "Analytics", "Data Science"},
            {"Tableau", "Tool", "Data Science"},
            {"Big Data", "Infrastructure", "Data Science"},
            {"Spark", "Framework", "Data Science"},
            {"Feature Engineering", "AI/ML", "Data Science"},
            {"Model Deployment", "MLOps", "Data Science"},
            {"TensorFlow", "Framework", "Data Science"},
            {"PyTorch", "Framework", "Data Science"},
        };

        for (String[] s : skills) {
            if (!skillRepository.existsByNameIgnoreCase(s[0])) {
                skillRepository.save(Skill.builder()
                        .name(s[0]).category(s[1]).domain(s[2])
                        .description(s[0] + " - " + s[1])
                        .build());
            }
        }
    }

    private void seedJobs() {
        // Information Technology — 6 jobs
        saveJob("Senior Java Developer", "Information Technology", "TechCorp India",
            "Build scalable Java Spring Boot microservices for enterprise clients.",
            new String[][]{{"Java",".9"},{"Spring Boot",".9"},{"Microservices",".8"},{"REST APIs",".8"},{"SQL",".7"},{"Docker",".6"},{"Git",".7"},{"System Design",".8"}});

        saveJob("Full Stack Engineer", "Information Technology", "InnovateTech",
            "Develop and maintain full stack web applications.",
            new String[][]{{"JavaScript",".9"},{"React",".8"},{"Node.js",".8"},{"SQL",".7"},{"REST APIs",".9"},{"Git",".7"},{"Docker",".5"},{"TypeScript",".6"}});

        saveJob("DevOps Engineer", "Information Technology", "CloudBase Systems",
            "Manage CI/CD pipelines and cloud infrastructure.",
            new String[][]{{"Docker",".9"},{"Kubernetes",".9"},{"CI/CD",".9"},{"Linux",".8"},{"Cloud AWS",".8"},{"DevOps",".9"},{"Git",".8"},{"Python",".5"}});

        saveJob("Machine Learning Engineer", "Information Technology", "AI Ventures",
            "Design and deploy ML models to production systems.",
            new String[][]{{"Machine Learning",".9"},{"Python",".9"},{"TensorFlow",".7"},{"Feature Engineering",".8"},{"Model Deployment",".8"},{"SQL",".6"},{"Cloud AWS",".6"},{"Deep Learning",".7"}});

        saveJob("Backend Python Developer", "Information Technology", "DataStream",
            "Build high-performance Python APIs and data pipelines.",
            new String[][]{{"Python",".9"},{"REST APIs",".8"},{"SQL",".8"},{"Redis",".6"},{"Docker",".7"},{"Git",".7"},{"Microservices",".6"}});

        saveJob("Cloud Solutions Architect", "Information Technology", "NexGen Cloud",
            "Architect scalable solutions on AWS and Azure platforms.",
            new String[][]{{"Cloud AWS",".9"},{"Cloud Azure",".8"},{"System Design",".9"},{"Microservices",".8"},{"Docker",".7"},{"Kubernetes",".7"},{"DevOps",".7"}});

        // Business & Finance — 6 jobs
        saveJob("Financial Analyst", "Business & Finance", "ValuePro Finance",
            "Analyze financial data and produce forecasts and reports.",
            new String[][]{{"Financial Analysis",".9"},{"Excel",".9"},{"Data Analysis",".8"},{"Accounting",".7"},{"Power BI",".6"},{"Risk Management",".6"}});

        saveJob("Project Manager", "Business & Finance", "GlobalOps",
            "Lead cross-functional teams to deliver projects on time.",
            new String[][]{{"Project Management",".9"},{"Agile",".8"},{"Scrum",".8"},{"Risk Management",".7"},{"Business Strategy",".6"},{"Excel",".6"}});

        saveJob("Business Analyst", "Business & Finance", "Synergy Corp",
            "Bridge the gap between stakeholders and technical teams.",
            new String[][]{{"Data Analysis",".9"},{"Excel",".8"},{"Power BI",".7"},{"Business Strategy",".7"},{"Agile",".6"},{"Project Management",".6"}});

        saveJob("Risk Manager", "Business & Finance", "SafeguardBank",
            "Identify and mitigate financial and operational risks.",
            new String[][]{{"Risk Management",".9"},{"Financial Analysis",".8"},{"Excel",".8"},{"Accounting",".7"},{"Data Analysis",".7"}});

        saveJob("Strategy Consultant", "Business & Finance", "McKinsight",
            "Drive business growth strategies for Fortune 500 clients.",
            new String[][]{{"Business Strategy",".9"},{"Data Analysis",".8"},{"Financial Analysis",".7"},{"Excel",".7"},{"Power BI",".6"}});

        saveJob("Data Analyst - Business", "Business & Finance", "Insights360",
            "Analyze business data and build interactive dashboards.",
            new String[][]{{"Data Analysis",".9"},{"Power BI",".9"},{"Excel",".8"},{"SQL",".7"},{"Tableau",".6"}});

        // Healthcare — 6 jobs
        saveJob("Clinical Research Associate", "Healthcare", "MedResearch Labs",
            "Coordinate and monitor clinical trials across sites.",
            new String[][]{{"Clinical Research",".9"},{"Epidemiology",".7"},{"Medical Coding",".6"},{"Pharmacology",".6"},{"Patient Care",".5"}});

        saveJob("Health Informatics Specialist", "Healthcare", "DigiHealth",
            "Manage electronic health records and health data systems.",
            new String[][]{{"Health Informatics",".9"},{"Healthcare IT",".9"},{"Medical Coding",".8"},{"Patient Care",".6"},{"SQL",".5"}});

        saveJob("Medical Coder", "Healthcare", "ClaimsPro",
            "Translate medical procedures and diagnoses into billing codes.",
            new String[][]{{"Medical Coding",".9"},{"Healthcare IT",".7"},{"Medical Imaging",".5"},{"Patient Care",".5"}});

        saveJob("Pharmacovigilance Scientist", "Healthcare", "PharmaWatch",
            "Monitor and report on drug safety and adverse events.",
            new String[][]{{"Pharmacology",".9"},{"Clinical Research",".8"},{"Epidemiology",".7"},{"Medical Writing",".6"}});

        saveJob("Chief Medical Informatics Officer", "Healthcare", "HealthNet",
            "Lead digital transformation of clinical data systems.",
            new String[][]{{"Healthcare IT",".9"},{"Health Informatics",".9"},{"Clinical Research",".7"},{"Patient Care",".6"},{"Medical Coding",".6"}});

        saveJob("Epidemiologist", "Healthcare", "PublicHealth Institute",
            "Study the spread and control of diseases in populations.",
            new String[][]{{"Epidemiology",".9"},{"Clinical Research",".8"},{"Statistics",".7"},{"Data Analysis",".6"},{"Medical Coding",".5"}});

        // Design — 6 jobs
        saveJob("Senior UI/UX Designer", "Design", "DesignLab",
            "Lead design for web and mobile products from concept to delivery.",
            new String[][]{{"UI/UX Design",".9"},{"Figma",".9"},{"Prototyping",".8"},{"User Research",".8"},{"Wireframing",".7"},{"Adobe XD",".6"}});

        saveJob("Product Designer", "Design", "Innovate UX",
            "Create user-centered product designs across platforms.",
            new String[][]{{"Figma",".9"},{"UI/UX Design",".9"},{"Prototyping",".8"},{"User Research",".7"},{"Wireframing",".7"}});

        saveJob("Graphic Designer", "Design", "CreativeHub",
            "Design marketing materials, social media, and branding.",
            new String[][]{{"Graphic Design",".9"},{"Adobe Illustrator",".9"},{"Figma",".7"},{"Motion Design",".6"},{"UI/UX Design",".5"}});

        saveJob("Motion Designer", "Design", "AnimatePro",
            "Create animated graphics for digital media and ads.",
            new String[][]{{"Motion Design",".9"},{"Adobe Illustrator",".7"},{"Graphic Design",".7"},{"UI/UX Design",".5"},{"Figma",".5"}});

        saveJob("UX Researcher", "Design", "ResearchFirst",
            "Conduct user studies and synthesize insights for product teams.",
            new String[][]{{"User Research",".9"},{"UI/UX Design",".8"},{"Wireframing",".7"},{"Prototyping",".6"},{"Figma",".5"}});

        saveJob("Design Systems Lead", "Design", "SystemCraft",
            "Build and maintain design systems for enterprise products.",
            new String[][]{{"Figma",".9"},{"UI/UX Design",".9"},{"Wireframing",".8"},{"Prototyping",".7"},{"Adobe XD",".6"}});

        // Data Science — 6 jobs
        saveJob("Data Scientist", "Data Science", "DataMinds",
            "Build predictive models and extract insights from large datasets.",
            new String[][]{{"Python",".9"},{"Machine Learning",".9"},{"Statistics",".8"},{"SQL",".7"},{"Data Visualization",".7"},{"Feature Engineering",".8"}});

        saveJob("ML Research Engineer", "Data Science", "AI Research Labs",
            "Research and implement state-of-the-art ML algorithms.",
            new String[][]{{"Machine Learning",".9"},{"Deep Learning",".9"},{"Python",".9"},{"TensorFlow",".8"},{"PyTorch",".8"},{"Statistics",".7"}});

        saveJob("Data Engineer", "Data Science", "PipelinePro",
            "Design and build scalable data pipelines and warehouses.",
            new String[][]{{"Python",".8"},{"SQL",".9"},{"Spark",".8"},{"Big Data",".8"},{"ETL Pipelines",".8"},{"Cloud AWS",".6"}});

        saveJob("NLP Engineer", "Data Science", "LinguaTech",
            "Build natural language processing systems for text analytics.",
            new String[][]{{"NLP",".9"},{"Python",".9"},{"Deep Learning",".8"},{"Machine Learning",".8"},{"TensorFlow",".6"}});

        saveJob("Business Intelligence Analyst", "Data Science", "InsightBI",
            "Create dashboards and reports to drive data-driven decisions.",
            new String[][]{{"Tableau",".9"},{"Power BI",".8"},{"SQL",".8"},{"Data Visualization",".9"},{"Statistics",".6"}});

        saveJob("Computer Vision Engineer", "Data Science", "VisionAI",
            "Develop image recognition and video analysis systems.",
            new String[][]{{"Machine Learning",".8"},{"Deep Learning",".9"},{"Python",".9"},{"TensorFlow",".8"},{"Model Deployment",".7"}});
    }

    private void saveJob(String title, String domain, String company, String desc, String[][] reqs) {
        List<Job.SkillRequirement> requirements = Arrays.stream(reqs)
                .map(r -> new Job.SkillRequirement(r[0], Double.parseDouble(r[1])))
                .toList();

        jobRepository.save(Job.builder()
                .title(title).domain(domain).company(company)
                .description(desc).requiredSkills(requirements)
                .build());
    }

    private void seedCareerPaths() {
        careerPathRepository.save(CareerPath.builder()
                .title("Backend Software Engineer Track")
                .domain("Information Technology")
                .description("Progress from junior developer to senior backend engineer")
                .skillSequence(List.of("Git", "SQL", "Java", "REST APIs", "Spring Boot",
                        "Docker", "Microservices", "System Design", "Cloud AWS", "Kubernetes"))
                .build());

        careerPathRepository.save(CareerPath.builder()
                .title("Business Analyst to Strategy Director")
                .domain("Business & Finance")
                .description("Grow from analyst to strategy leadership roles")
                .skillSequence(List.of("Excel", "Data Analysis", "Agile", "Power BI",
                        "Project Management", "Scrum", "Risk Management", "Business Strategy",
                        "Financial Analysis", "Leadership"))
                .build());

        careerPathRepository.save(CareerPath.builder()
                .title("Clinical to Health Informatics Leader")
                .domain("Healthcare")
                .description("Transition from clinical practice to health IT leadership")
                .skillSequence(List.of("Patient Care", "Medical Coding", "Clinical Research",
                        "Healthcare IT", "Health Informatics", "Epidemiology",
                        "Medical Imaging", "Pharmacology"))
                .build());

        careerPathRepository.save(CareerPath.builder()
                .title("UI/UX Design Career Path")
                .domain("Design")
                .description("From visual designer to UX leadership")
                .skillSequence(List.of("Wireframing", "Figma", "Graphic Design",
                        "Prototyping", "UI/UX Design", "User Research",
                        "Adobe XD", "Motion Design", "Design Systems"))
                .build());

        careerPathRepository.save(CareerPath.builder()
                .title("Data Science to ML Engineering")
                .domain("Data Science")
                .description("From data analyst to machine learning engineer")
                .skillSequence(List.of("Python", "SQL", "Statistics", "R", "Data Visualization",
                        "Machine Learning", "Feature Engineering", "Deep Learning",
                        "TensorFlow", "Model Deployment", "Spark"))
                .build());
    }

    private void seedCourses() {
        // Information Technology
        saveCourse("Python for Everybody", "Coursera (University of Michigan)",
            "Information Technology",
            "Learn Python from scratch with hands-on exercises covering data structures and file I/O.",
            "https://www.coursera.org/specializations/python",
            "Beginner",
            List.of("Python", "REST APIs", "SQL"));

        saveCourse("Full-Stack Web Development with React", "Coursera (HK University)",
            "Information Technology",
            "Build full-stack web applications using React, Node.js, and MongoDB.",
            "https://www.coursera.org/specializations/full-stack-react",
            "Intermediate",
            List.of("JavaScript", "React", "Node.js", "REST APIs", "MongoDB"));

        saveCourse("Docker & Kubernetes: The Complete Guide", "Udemy",
            "Information Technology",
            "Master containerization and orchestration with Docker and Kubernetes in production.",
            "https://www.udemy.com/course/docker-and-kubernetes-the-complete-guide/",
            "Intermediate",
            List.of("Docker", "Kubernetes", "DevOps", "CI/CD", "Cloud AWS"));

        saveCourse("Machine Learning Specialization", "Coursera (Stanford/DeepLearning.AI)",
            "Information Technology",
            "Comprehensive ML course covering supervised learning, neural networks, and deployment.",
            "https://www.coursera.org/specializations/machine-learning-introduction",
            "Intermediate",
            List.of("Machine Learning", "Python", "Statistics", "Feature Engineering"));

        saveCourse("Spring Boot Microservices", "Udemy",
            "Information Technology",
            "Design and implement production-ready microservices with Spring Boot and Docker.",
            "https://www.udemy.com/course/microservices-with-spring-boot-and-spring-cloud/",
            "Advanced",
            List.of("Spring Boot", "Microservices", "Java", "Docker", "REST APIs"));

        saveCourse("AWS Cloud Practitioner Essentials", "AWS Training",
            "Information Technology",
            "Build foundational understanding of AWS Cloud concepts, services, and security.",
            "https://aws.amazon.com/training/course-descriptions/cloud-practitioner-essentials/",
            "Beginner",
            List.of("Cloud AWS", "DevOps", "System Design", "Cybersecurity"));

        // Data Science
        saveCourse("Data Science Professional Certificate", "Coursera (IBM)",
            "Data Science",
            "Hands-on data science with Python, SQL, Jupyter, and machine learning tools.",
            "https://www.coursera.org/professional-certificates/ibm-data-science",
            "Beginner",
            List.of("Python", "SQL", "Statistics", "Data Visualization", "Machine Learning"));

        saveCourse("Deep Learning Specialization", "Coursera (DeepLearning.AI)",
            "Data Science",
            "Master deep learning techniques including CNNs, RNNs, and optimization algorithms.",
            "https://www.coursera.org/specializations/deep-learning",
            "Advanced",
            List.of("Deep Learning", "TensorFlow", "PyTorch", "Machine Learning", "Python"));

        saveCourse("Tableau for Data Science", "Udemy",
            "Data Science",
            "Learn to build impactful dashboards and data stories with Tableau.",
            "https://www.udemy.com/course/tableau10/",
            "Beginner",
            List.of("Tableau", "Data Visualization", "Statistics", "Power BI"));

        saveCourse("Big Data with Apache Spark", "edX (Berkeley)",
            "Data Science",
            "Process large-scale datasets using Apache Spark and distributed computing.",
            "https://www.edx.org/course/big-data-analysis-with-apache-spark",
            "Advanced",
            List.of("Spark", "Big Data", "Python", "SQL", "Feature Engineering"));

        // Business & Finance
        saveCourse("Financial Analysis & Valuation", "Coursera (Wharton)",
            "Business & Finance",
            "Learn financial statement analysis, DCF modeling, and corporate valuation techniques.",
            "https://www.coursera.org/learn/financial-analysis",
            "Intermediate",
            List.of("Financial Analysis", "Excel", "Accounting", "Risk Management"));

        saveCourse("Project Management Professional (PMP) Prep", "Udemy",
            "Business & Finance",
            "Complete PMP exam preparation covering all PMBOK 7th edition domains.",
            "https://www.udemy.com/course/pmp-pmbok6-36-pdus/",
            "Intermediate",
            List.of("Project Management", "Agile", "Scrum", "Risk Management", "Business Strategy"));

        saveCourse("Data Analysis with Excel & Power BI", "Coursera (Microsoft)",
            "Business & Finance",
            "Transform raw data into insights using Excel pivot tables and Power BI dashboards.",
            "https://www.coursera.org/professional-certificates/microsoft-power-bi-data-analyst",
            "Beginner",
            List.of("Excel", "Power BI", "Data Analysis", "Tableau"));

        // Healthcare
        saveCourse("Health Informatics on FHIR", "Coursera (Johns Hopkins)",
            "Healthcare",
            "Understand how FHIR standards and EHR systems modernize clinical data exchange.",
            "https://www.coursera.org/learn/fhir",
            "Intermediate",
            List.of("Health Informatics", "Healthcare IT", "Medical Coding", "Patient Care"));

        saveCourse("Clinical Research Fundamentals", "edX (Harvard)",
            "Healthcare",
            "Core concepts of clinical trial design, IRB processes, and regulatory compliance.",
            "https://www.edx.org/course/clinical-research-fundamentals",
            "Beginner",
            List.of("Clinical Research", "Epidemiology", "Pharmacology", "Medical Writing"));

        saveCourse("Medical Coding (CPC Certification Prep)", "AAPC Online",
            "Healthcare",
            "Prepare for the CPC certification with ICD-10, CPT, and HCPCS coding systems.",
            "https://www.aapc.com/training/medical-coding-course.aspx",
            "Beginner",
            List.of("Medical Coding", "Healthcare IT", "Patient Care"));

        // Design
        saveCourse("Google UX Design Professional Certificate", "Coursera (Google)",
            "Design",
            "Complete UX design process from research and wireframing to prototyping in Figma.",
            "https://www.coursera.org/professional-certificates/google-ux-design",
            "Beginner",
            List.of("UI/UX Design", "Figma", "Wireframing", "Prototyping", "User Research"));

        saveCourse("Advanced Figma: Design Systems & Components", "Udemy",
            "Design",
            "Build scalable design systems, component libraries, and auto layouts in Figma.",
            "https://www.udemy.com/course/figma-ux-ui-design-user-experience-tutorial-course/",
            "Advanced",
            List.of("Figma", "UI/UX Design", "Adobe XD", "Prototyping"));

        saveCourse("Motion Design with Adobe After Effects", "LinkedIn Learning",
            "Design",
            "Create professional motion graphics and animations for digital media and advertising.",
            "https://www.linkedin.com/learning/after-effects-essential-training",
            "Intermediate",
            List.of("Motion Design", "Adobe Illustrator", "Graphic Design"));
    }

    private void saveCourse(String title, String provider, String domain,
                            String description, String url, String level,
                            List<String> skills) {
        courseRepository.save(Course.builder()
                .title(title)
                .provider(provider)
                .domain(domain)
                .description(description)
                .url(url)
                .level(level)
                .skillsCovered(skills)
                .build());
    }

    private void seedTestUser() {
        String testEmail = "test@niet.co.in";
        if (userRepository.existsByEmail(testEmail)) return;

        User testUser = User.builder()
                .fullName("Test User NIET")
                .email(testEmail)
                .passwordHash(passwordEncoder.encode("Test@1234"))
                .domain("Information Technology")
                .onboardingComplete(true)
                .build();
        userRepository.save(testUser);

        // Add 8 pre-set IT skills
        String[][] testSkills = {
            {"Python", "0.80"},
            {"Java", "0.70"},
            {"SQL", "0.75"},
            {"Git", "0.90"},
            {"REST APIs", "0.65"},
            {"Docker", "0.50"},
            {"Machine Learning", "0.40"},
            {"Spring Boot", "0.60"}
        };

        for (String[] ts : testSkills) {
            skillRepository.findByNameIgnoreCase(ts[0]).ifPresent(skill -> {
                userSkillRepository.save(UserSkill.builder()
                        .user(testUser)
                        .skill(skill)
                        .proficiencyWeight(new BigDecimal(ts[1]))
                        .build());
            });
        }
    }
}
