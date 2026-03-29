package com.careerguide.service;

import com.careerguide.dto.ApiDtos.*;
import com.careerguide.entity.*;
import com.careerguide.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.*;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class SgiService {

    private final JobRepository jobRepository;
    private final UserService userService;
    private final UserSkillRepository userSkillRepository;
    private final RestTemplate restTemplate;

    @Value("${app.ai.service.url}")
    private String aiServiceUrl;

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

        Map<String, Object> request = new HashMap<>();
        request.put("user_skills", userSkillsPayload);
        request.put("job_requirements", jobReqsPayload);

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(request, headers);

        ResponseEntity<Map> response = restTemplate.postForEntity(
                aiServiceUrl + "/analyze-gap", entity, Map.class);

        Map<String, Object> body = response.getBody();
        double sgiRaw = ((Number) body.get("sgi_score")).doubleValue();
        double confRaw = ((Number) body.get("confidence_score")).doubleValue();
        double readiness = Math.round((1.0 - sgiRaw) * 1000.0) / 10.0;

        List<Map<String, Object>> matchedRaw = (List<Map<String, Object>>) body.get("matched_skills");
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
}
