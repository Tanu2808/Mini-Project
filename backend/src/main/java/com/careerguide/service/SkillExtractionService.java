package com.careerguide.service;

import com.careerguide.dto.ApiDtos.UserSkillDto;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.*;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class SkillExtractionService {

    private final RestTemplate restTemplate;

    @Value("${app.ai.service.url}")
    private String aiServiceUrl;

    /**
     * Extracts skills from arbitrary text by proxying to the Flask AI service.
     * Returns a list of normalized skill DTOs.
     */
    public List<UserSkillDto> extractFromText(String text) {
        Map<String, String> request = new HashMap<>();
        request.put("text", text);

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        HttpEntity<Map<String, String>> entity = new HttpEntity<>(request, headers);

        @SuppressWarnings("unchecked")
        ResponseEntity<Map<String, Object>> response = restTemplate.postForEntity(
                aiServiceUrl + "/extract-skills", entity, (Class<Map<String, Object>>) (Class<?>) Map.class);

        Map<String, Object> body = response.getBody();
        if (body == null) return List.of();

        @SuppressWarnings("unchecked")
        List<Map<String, Object>> skillsFound = (List<Map<String, Object>>) body.get("skills_found");
        if (skillsFound == null) return List.of();

        return skillsFound.stream().map(s -> UserSkillDto.builder()
                .skillName((String) s.get("name"))
                .category((String) s.getOrDefault("category", "General"))
                .domain((String) s.getOrDefault("domain", "Unknown"))
                .build()
        ).collect(Collectors.toList());
    }
}
