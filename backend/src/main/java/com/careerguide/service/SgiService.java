package com.careerguide.service;

import com.careerguide.dto.ApiDtos.*;
import com.careerguide.entity.*;
import com.careerguide.repository.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestTemplate;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.*;
import java.util.stream.Collectors;

/**
 * SGI computation service.
 * Delegates vector math to the Flask AI microservice via /analyze-gap.
 *
 * Task 4 addition: after a COMPLETE_COURSE interaction the method
 * {@link #recomputeSgiAfterCourseCompletion(String)} is called asynchronously
 * to refresh SGI for the user's top-3 target jobs.  No WebSocket is emitted;
 * the paper only requires the recomputation to happen.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class SgiService {

    private final JobRepository jobRepository;
    private final UserService userService;
    private final UserSkillRepository userSkillRepository;
    private final RecommendationRepository recommendationRepository;
    private final RestTemplate restTemplate;

    @Value("${app.ai.service.url}")
    private String aiServiceUrl;

    // ─── SGI computation for a single job ────────────────────────────────────

    public SgiResponse computeSgiForJob(String jobId) {
        User user = userService.getCurrentUser();
        Job job = jobRepository.findById(jobId)
                .orElseThrow(() -> new RuntimeException("Job not found: " + jobId));

        List<UserSkill> userSkills = userSkillRepository.findByUserId(user.getId());

        List<Map<String, Object>> userSkillsPayload = userSkills.stream().map(us -> {
            Map<String, Object> m = new HashMap<>();
            m.put("name", us.getSkill().getName());
            m.put("weight", us.getProficiencyWeight().doubleValue());
            return m;
        }).collect(Collectors.toList());

        List<Map<String, Object>> jobReqsPayload = job.getRequiredSkills() == null ? List.of() :
            job.getRequiredSkills().stream().map(rs -> {
                Map<String, Object> m = new HashMap<>();
                m.put("name", rs.getName());
                m.put("importance", rs.getImportance());
                return m;
            }).collect(Collectors.toList());

        Map<String, Object> aiRequest = new HashMap<>();
        aiRequest.put("user_skills", userSkillsPayload);
        aiRequest.put("job_requirements", jobReqsPayload);
        aiRequest.put("job_id", jobId);  // pass job_id so Flask can use TF-IDF weights

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(aiRequest, headers);

        @SuppressWarnings("rawtypes")
        ResponseEntity<Map> response = restTemplate.postForEntity(
                aiServiceUrl + "/analyze-gap", entity, Map.class);

        @SuppressWarnings("unchecked")
        Map<String, Object> body = (Map<String, Object>) Objects.requireNonNullElse(
                response.getBody(), Collections.emptyMap());

        double sgiRaw  = ((Number) Objects.requireNonNullElse(body.get("sgi_score"),  1.0)).doubleValue();
        double confRaw = ((Number) Objects.requireNonNullElse(body.get("confidence_score"), 0.0)).doubleValue();
        double readiness = Math.round((1.0 - sgiRaw) * 1000.0) / 10.0;

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> matchedRaw = (List<Map<String, Object>>) body.get("matched_skills");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> missingRaw = (List<Map<String, Object>>) body.get("missing_skills_ranked");

        List<String> matched = matchedRaw == null ? List.of() :
            matchedRaw.stream().map(m -> (String) m.get("name")).collect(Collectors.toList());
        List<String> missing = missingRaw == null ? List.of() :
            missingRaw.stream().map(m -> (String) m.get("name")).collect(Collectors.toList());

        return SgiResponse.builder()
                .jobId(jobId)
                .jobTitle(job.getTitle())
                .sgiScore(BigDecimal.valueOf(sgiRaw).setScale(3, RoundingMode.HALF_UP))
                .confidenceScore(BigDecimal.valueOf(confRaw).setScale(3, RoundingMode.HALF_UP))
                .readinessPercent(readiness)
                .matchedSkills(matched)
                .missingSkills(missing)
                .build();
    }

    // ─── Skill-gap aggregation ────────────────────────────────────────────────

    public List<GapSkillDto> getSkillGap() {
        User user = userService.getCurrentUser();
        List<UserSkill> userSkills = userSkillRepository.findByUserId(user.getId());
        Set<String> userSkillNames = userSkills.stream()
                .map(us -> us.getSkill().getName().toLowerCase())
                .collect(Collectors.toSet());

        List<Job> allJobs = jobRepository.findAll();
        Map<String, Double> importanceAccum = new LinkedHashMap<>();

        for (Job job : allJobs) {
            if (job.getRequiredSkills() == null) continue;
            for (Job.SkillRequirement req : job.getRequiredSkills()) {
                String name = req.getName().toLowerCase();
                if (!userSkillNames.contains(name)) {
                    importanceAccum.merge(req.getName(), req.getImportance(), Double::sum);
                }
            }
        }

        return importanceAccum.entrySet().stream()
                .sorted(Map.Entry.<String, Double>comparingByValue().reversed())
                .map(e -> GapSkillDto.builder()
                        .name(e.getKey())
                        .importance(Math.round(e.getValue() * 100.0) / 100.0)
                        .build())
                .collect(Collectors.toList());
    }

    // ─── Task 4: Async SGI refresh after course completion ───────────────────

    /**
     * Called asynchronously when a COMPLETE_COURSE interaction is logged.
     * Recomputes SGI for the user's top-3 persisted recommendation jobs
     * and updates the stored scores without emitting a WebSocket event.
     *
     * @param userId the user whose SGI should be refreshed
     */
    @Async
    @Transactional
    public void recomputeSgiAfterCourseCompletion(String userId) {
        log.info("Async SGI recomputation triggered for user {}", userId);

        // Get existing recommendations sorted by score (best first)
        List<Recommendation> topRecs = recommendationRepository
                .findByUserIdOrderByFinalScoreAsc(userId);

        if (topRecs.isEmpty()) {
            log.info("No persisted recommendations found for user {} — skipping SGI refresh.", userId);
            return;
        }

        List<UserSkill> userSkills = userSkillRepository.findByUserId(userId);
        List<Map<String, Object>> userSkillsPayload = userSkills.stream().map(us -> {
            Map<String, Object> m = new HashMap<>();
            m.put("name", us.getSkill().getName());
            m.put("weight", us.getProficiencyWeight().doubleValue());
            return m;
        }).collect(Collectors.toList());

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        // Recompute SGI for top-3 jobs only
        int limit = Math.min(3, topRecs.size());
        for (int i = 0; i < limit; i++) {
            Recommendation rec = topRecs.get(i);
            String jobId = rec.getJob().getId();

            try {
                Map<String, Object> aiRequest = new HashMap<>();
                aiRequest.put("user_skills", userSkillsPayload);
                aiRequest.put("job_requirements", buildJobReqsPayload(rec.getJob()));
                aiRequest.put("job_id", jobId);

                HttpEntity<Map<String, Object>> entity = new HttpEntity<>(aiRequest, headers);

                @SuppressWarnings("rawtypes")
                ResponseEntity<Map> response = restTemplate.postForEntity(
                        aiServiceUrl + "/analyze-gap", entity, Map.class);

                @SuppressWarnings("unchecked")
                Map<String, Object> body = (Map<String, Object>) Objects.requireNonNullElse(
                        response.getBody(), Collections.emptyMap());

                double newSgi  = ((Number) Objects.requireNonNullElse(body.get("sgi_score"),  rec.getSgiScore())).doubleValue();
                double newConf = ((Number) Objects.requireNonNullElse(body.get("confidence_score"), 0.0)).doubleValue();

                rec.setSgiScore(BigDecimal.valueOf(newSgi).setScale(3, RoundingMode.HALF_UP));
                rec.setConfidenceScore(BigDecimal.valueOf(newConf).setScale(3, RoundingMode.HALF_UP));
                // Keep hybridScore aligned (CF part unchanged, only cosine updated)
                if (rec.getCfScore() != null) {
                    double hybrid = 0.6 * newSgi + 0.4 * rec.getCfScore().doubleValue();
                    rec.setHybridScore(BigDecimal.valueOf(hybrid).setScale(3, RoundingMode.HALF_UP));
                    rec.setFinalScore(rec.getHybridScore());
                } else {
                    rec.setFinalScore(BigDecimal.valueOf(newSgi).setScale(3, RoundingMode.HALF_UP));
                }

                recommendationRepository.save(rec);
                log.info("Updated SGI for user {} / job {}: new sgi={}", userId, jobId, newSgi);

            } catch (RestClientException ex) {
                log.warn("Failed to recompute SGI for user {} / job {}: {}", userId, jobId, ex.getMessage());
            }
        }

        log.info("Async SGI recomputation complete for user {} ({} jobs updated).", userId, limit);
    }

    // ─── Private helpers ──────────────────────────────────────────────────────

    private List<Map<String, Object>> buildJobReqsPayload(Job job) {
        if (job.getRequiredSkills() == null) return List.of();
        return job.getRequiredSkills().stream().map(rs -> {
            Map<String, Object> m = new HashMap<>();
            m.put("name", rs.getName());
            m.put("importance", rs.getImportance());
            return m;
        }).collect(Collectors.toList());
    }
}
