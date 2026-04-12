package com.careerguide.service;

import com.careerguide.dto.ApiDtos.*;
import com.careerguide.entity.*;
import com.careerguide.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestTemplate;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.*;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class RecommendationService {

    private final RecommendationRepository recommendationRepository;
    private final UserRepository userRepository;
    private final UserSkillRepository userSkillRepository;
    private final JobRepository jobRepository;
    private final RestTemplate restTemplate;

    @Value("${app.ai.service.url}")
    private String aiServiceUrl;

    public List<RecommendationResponse> getRecommendations(String userId) {
        List<Recommendation> recs = recommendationRepository.findByUserIdOrderByFinalScoreAsc(userId);
        return recs.stream().map(this::toResponse).collect(Collectors.toList());
    }

    @Transactional
    public List<RecommendationResponse> refreshRecommendations(String userId) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new RuntimeException("User not found"));

        List<UserSkill> userSkills = userSkillRepository.findByUserId(userId);
        List<Job> allJobs = jobRepository.findAll();

        // Build user_skills payload for Flask
        List<Map<String, Object>> userSkillsPayload = userSkills.stream().map(us -> {
            Map<String, Object> m = new HashMap<>();
            m.put("name", us.getSkill().getName());
            m.put("weight", us.getProficiencyWeight().doubleValue());
            return m;
        }).collect(Collectors.toList());

        // Build all_jobs payload
        List<Map<String, Object>> allJobsPayload = allJobs.stream().map(job -> {
            Map<String, Object> m = new HashMap<>();
            m.put("id", job.getId());
            List<Map<String, Object>> reqSkills = job.getRequiredSkills() == null ? List.of() :
                job.getRequiredSkills().stream().map(rs -> {
                    Map<String, Object> sm = new HashMap<>();
                    sm.put("name", rs.getName());
                    sm.put("importance", rs.getImportance());
                    return sm;
                }).collect(Collectors.toList());
            m.put("required_skills", reqSkills);
            return m;
        }).collect(Collectors.toList());

        // Optionally gather all users for collaborative filtering
        List<Map<String, Object>> allUsersPayload = buildAllUsersPayload(userId);

        Map<String, Object> flaskRequest = new HashMap<>();
        flaskRequest.put("user_id", userId);
        flaskRequest.put("user_skills", userSkillsPayload);
        flaskRequest.put("all_jobs", allJobsPayload);
        flaskRequest.put("all_users", allUsersPayload);

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(flaskRequest, headers);

        ResponseEntity<Map> response = restTemplate.postForEntity(
                aiServiceUrl + "/recommend", entity, Map.class);

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> recsList = (List<Map<String, Object>>) response.getBody().get("recommendations");

        // Delete old recommendations for user
        recommendationRepository.deleteByUserId(userId);

        // Save new ones
        List<Recommendation> saved = new ArrayList<>();
        for (Map<String, Object> rec : recsList) {
            String jobId = (String) rec.get("job_id");
            Job job = jobRepository.findById(jobId).orElse(null);
            if (job == null) continue;

            double sgiRaw   = ((Number) rec.get("sgi_score")).doubleValue();
            double finalRaw  = rec.containsKey("hybrid_score")
                    ? ((Number) rec.get("hybrid_score")).doubleValue()
                    : ((Number) rec.get("final_score")).doubleValue();
            double cfRaw     = rec.containsKey("cf_score")
                    ? ((Number) rec.get("cf_score")).doubleValue()
                    : finalRaw;
            double hybridRaw = finalRaw;
            double confRaw   = ((Number) rec.get("confidence_score")).doubleValue();
            int similarCount = rec.containsKey("similar_user_count")
                    ? ((Number) rec.get("similar_user_count")).intValue()
                    : 0;

            @SuppressWarnings("unchecked")
            List<String> matched = (List<String>) rec.get("matched_skills");
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> missingRaw = (List<Map<String, Object>>) rec.get("missing_skills");
            List<Recommendation.MissingSkill> missing = missingRaw == null ? List.of() :
                missingRaw.stream().map(ms -> new Recommendation.MissingSkill(
                    (String) ms.get("name"),
                    ((Number) ms.get("importance")).doubleValue()
                )).collect(Collectors.toList());

            String explanation = (String) rec.get("explanation");

            Recommendation recommendation = Recommendation.builder()
                    .user(user)
                    .job(job)
                    .sgiScore(BigDecimal.valueOf(sgiRaw).setScale(3, RoundingMode.HALF_UP))
                    .finalScore(BigDecimal.valueOf(finalRaw).setScale(3, RoundingMode.HALF_UP))
                    .cfScore(BigDecimal.valueOf(cfRaw).setScale(3, RoundingMode.HALF_UP))
                    .hybridScore(BigDecimal.valueOf(hybridRaw).setScale(3, RoundingMode.HALF_UP))
                    .confidenceScore(BigDecimal.valueOf(confRaw).setScale(3, RoundingMode.HALF_UP))
                    .similarUserCount(similarCount)
                    .matchedSkills(matched)
                    .missingSkills(missing)
                    .explanation(explanation)
                    .build();

            saved.add(recommendationRepository.save(recommendation));
        }

        return saved.stream().map(this::toResponse).collect(Collectors.toList());
    }

    public RecommendationResponse explainRecommendation(String userId, String jobId) {
        List<Recommendation> recs = recommendationRepository.findByUserIdOrderByFinalScoreAsc(userId);
        return recs.stream()
                .filter(r -> r.getJob().getId().equals(jobId))
                .findFirst()
                .map(this::toResponse)
                .orElseThrow(() -> new RuntimeException("Recommendation not found for jobId: " + jobId));
    }

    private List<Map<String, Object>> buildAllUsersPayload(String excludeUserId) {
        return userRepository.findAll().stream()
            .filter(u -> !u.getId().equals(excludeUserId))
            .map(u -> {
                Map<String, Object> um = new HashMap<>();
                um.put("user_id", u.getId());
                List<Map<String, Object>> skills = userSkillRepository.findByUserId(u.getId()).stream()
                    .map(us -> {
                        Map<String, Object> sm = new HashMap<>();
                        sm.put("name", us.getSkill().getName());
                        sm.put("weight", us.getProficiencyWeight().doubleValue());
                        return sm;
                    }).collect(Collectors.toList());
                um.put("skills", skills);
                return um;
            }).collect(Collectors.toList());
    }

    private RecommendationResponse toResponse(Recommendation r) {
        List<RecommendationResponse.MissingSkillDto> missing = r.getMissingSkills() == null ? List.of() :
            r.getMissingSkills().stream()
                .map(ms -> new RecommendationResponse.MissingSkillDto(ms.getName(), ms.getImportance()))
                .collect(Collectors.toList());

        return RecommendationResponse.builder()
                .id(r.getId())
                .jobId(r.getJob().getId())
                .jobTitle(r.getJob().getTitle())
                .company(r.getJob().getCompany())
                .domain(r.getJob().getDomain())
                .sgiScore(r.getSgiScore())
                .finalScore(r.getFinalScore())
                .cfScore(r.getCfScore())
                .hybridScore(r.getHybridScore() != null ? r.getHybridScore() : r.getFinalScore())
                .confidenceScore(r.getConfidenceScore())
                .similarUserCount(r.getSimilarUserCount())
                .matchedSkills(r.getMatchedSkills())
                .missingSkills(missing)
                .explanation(r.getExplanation())
                .build();
    }
}
